"""Google Cloud adapters. SDK imports are lazy so the offline demo stays lightweight."""
import json
import math
import os
from functools import lru_cache


@lru_cache
def client():
    from google import genai
    if os.getenv("AI_PROVIDER") == "gemini-api":
        if os.getenv("GEMINI_FREE_TIER_CONFIRMED") != "1":
            raise RuntimeError("Confirm the AI Studio project's Free tier before enabling Gemini.")
        from google.genai import types
        return genai.Client(api_key=os.environ["GEMINI_API_KEY"], vertexai=False,
            http_options=types.HttpOptions(timeout=25000, retry_options=types.HttpRetryOptions(attempts=1)))
    return genai.Client(vertexai=True, project=os.environ["GOOGLE_CLOUD_PROJECT"],
                        location=os.getenv("GOOGLE_CLOUD_LOCATION", "us-central1"))


def response_shape(context):
    """Constrain each task to the object shape consumed by the application."""
    if "passages" in context:
        key = "evidence"
        fields = {"id": {"type": "string"}, "quote": {"type": "string"}}
    elif "sources" in context:
        key = "questions"
        fields = {name: {"type": "string"} for name in ("id", "quote", "prompt")}
        fields.update(options={"type": "array", "items": {"type": "string"}, "minItems": 4, "maxItems": 4},
                      correct={"type": "integer", "minimum": 0, "maximum": 3})
    else:
        key = "order"
        fields = None
    item = {"type": "object", "properties": fields, "required": list(fields)} if fields else {"type": "string"}
    return key, {"type": "object", "properties": {key: {"type": "array", "items": item}}, "required": [key]}


def decode_response(text, key):
    result = json.loads(text)
    # Older responses can be a bare array despite a JSON-object instruction.
    if isinstance(result, list):
        result = {key: result}
    if not isinstance(result, dict) or not isinstance(result.get(key), list):
        raise ValueError("The model returned an invalid structured response.")
    valid = []
    for item in result[key]:
        if key == "order":
            if isinstance(item, str):
                valid.append(item)
        elif isinstance(item, dict) and all(isinstance(item.get(name), str) for name in ("id", "quote")):
            if key == "evidence" or (isinstance(item.get("prompt"), str)
                    and isinstance(item.get("options"), list) and len(item["options"]) == 4
                    and all(isinstance(option, str) for option in item["options"])
                    and type(item.get("correct")) is int and 0 <= item["correct"] < 4):
                valid.append(item)
    return {key: valid}


def chat(system, context):
    from google.genai import types
    key, schema = response_shape(context)
    response = client().models.generate_content(
        model=os.environ["GEMINI_MODEL"] if os.getenv("AI_PROVIDER") == "gemini-api" else os.environ["GCP_CHAT_MODEL"],
        contents=json.dumps(context),
        config=types.GenerateContentConfig(
            system_instruction=system, temperature=0.2, response_mime_type="application/json",
            max_output_tokens=8192, response_json_schema=schema))
    return decode_response(response.text, key)


def embedding(text, query=False):
    if os.getenv("EMBEDDING_PROVIDER") == "local":
        # Identical deterministic lexical vectors for documents and queries.
        # This profile never invokes a paid model and must use its own database.
        import hashlib
        from learning import normalized_words
        values = [0.0] * 768
        for token in normalized_words(text):
            digest = hashlib.sha256(token.encode("utf-8")).digest()
            values[int.from_bytes(digest[:4], "big") % 768] += 1.0
        norm = math.sqrt(sum(value * value for value in values)) or 1.0
        return json.dumps([value / norm for value in values])
    from google.genai import types
    response = client().models.embed_content(
        model=os.getenv("GCP_EMBEDDING_MODEL", "gemini-embedding-001"), contents=text,
        config=types.EmbedContentConfig(
            task_type="RETRIEVAL_QUERY" if query else "RETRIEVAL_DOCUMENT", output_dimensionality=768))
    values = response.embeddings[0].values
    if len(values) != 768 or not all(math.isfinite(v) for v in values):
        raise ValueError("The embedding model must return 768 finite values.")
    return "[" + ",".join(str(v) for v in values) + "]"


def ready():
    from storage import db
    with db() as conn:
        conn.execute("SELECT id FROM course_chunks LIMIT 0")


def write_chunks(chunks):
    from storage import db
    # Generate vectors before opening a database transaction.
    prepared = [(chunk, embedding(chunk["title"] + " " + chunk["excerpt"])) for chunk in chunks]
    with db() as conn:
        for chunk, vector in prepared:
            conn.execute(
                "INSERT INTO course_chunks (id,course,topic,data,embedding) VALUES (?,?,?,?::jsonb,?::vector) "
                "ON CONFLICT (id) DO UPDATE SET data=EXCLUDED.data, embedding=EXCLUDED.embedding",
                (chunk["id"],chunk["course"],chunk["topic"],json.dumps(chunk),vector))


def collection(course, topic=None):
    from storage import db, rows
    sql = "SELECT data FROM course_chunks WHERE course=?"
    args = [course]
    if topic:
        sql += " AND topic=?"
        args.append(topic)
    with db() as conn:
        return [row["data"] for row in rows(conn,sql,*args)]


def retrieve(course, query):
    from storage import db, rows
    vector = embedding(query,query=True)
    with db() as conn:
        # Course restriction is applied before ranking, including for uploaded documents.
        return [row["data"] for row in rows(
            conn,"SELECT data FROM course_chunks WHERE course=? ORDER BY embedding <=> ?::vector, id LIMIT 24",
            course,vector)]


def save_file(course, topic, filename, data):
    import hashlib
    from google.cloud import storage
    key = hashlib.sha256(course.encode()+topic.encode()+filename.encode()+data).hexdigest()
    blob = storage.Client().bucket(os.environ["GCS_BUCKET"]).blob(f"{key}/{filename}")
    blob.metadata = {"course":course,"topic":topic}
    from google.api_core.exceptions import PreconditionFailed
    try:
        blob.upload_from_string(data,content_type="application/octet-stream",if_generation_match=0)
    except PreconditionFailed:
        # Content-addressed object already exists after a prior or concurrent upload.
        pass
