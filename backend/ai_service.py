import base64
import hmac
import os
from pathlib import Path
from urllib.request import Request, urlopen
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field
from cloud_secrets import load_secrets
load_secrets()
import learning as engine
from career import focus_for

app = FastAPI(title="Eduleem AI engine", docs_url=None, redoc_url=None)
SECRET = os.getenv("AI_INTERNAL_TOKEN", "local-development-only")


class Job(BaseModel):
    task: str
    course: str
    topic: str = Field(default="", max_length=100)
    query: str = Field(default="", max_length=3500)
    style: str = "multiple-choice"
    count: int = Field(default=10, ge=1, le=10)
    file: str = Field(default="", max_length=180)
    data: str = Field(default="", max_length=7_000_000)
    results: list[dict] = Field(default_factory=list, max_length=60)


def save_file(course, topic, filename, data):
    # Originals are stored separately from searchable chunks.
    import hashlib
    key = hashlib.sha256(course.encode()+topic.encode()+filename.encode()+data).hexdigest()
    clean = filename.replace("\\","/").rsplit("/",1)[-1]
    if os.getenv("GCS_BUCKET"):
        from gcp import save_file as save_gcs
        save_gcs(course,topic,clean,data)
        return
    out = engine.DATA / "uploads"
    out.mkdir(parents=True, exist_ok=True)
    (out / key).write_bytes(data)


@app.get("/health/live")
def live():
    return {"status":"ok"}


@app.get("/health/ready")
def ready():
    if engine.GCP_SEARCH:
        from gcp import ready as gcp_ready
        gcp_ready()
    else:
        with engine.local() as db:
            db.execute("SELECT 1").fetchone()
    return {"status":"ready","provider":engine.MODE}


@app.post("/jobs")
def jobs(job: Job, x_internal_token: str = Header(default="")):
    if not hmac.compare_digest(x_internal_token, SECRET):
        raise HTTPException(403, "Internal service only.")
    if job.course not in engine.CURRICULUM:
        raise HTTPException(422,"Unknown course.")
    try:
        if job.task == "tutor":
            return engine.tutor(job.course,job.query)
        if job.task == "quiz":
            return {"questions":engine.make_quiz(job.course,job.topic or None,job.count,job.style)}
        if job.task == "topics":
            all_topics = dict.fromkeys(c["topic"] for c in engine.collection(job.course))
            return {"topics":list(all_topics),"provider":engine.MODE}
        if job.task == "upload":
            raw = base64.b64decode(job.data, validate=True)
            if len(raw) > 5 * 1024 * 1024:
                raise ValueError("File is larger than 5 MB.")
            filename, pages = engine.parse_upload(job.file,raw)
            if not any(p.strip() for p in pages):
                raise ValueError("No readable text found. Scanned PDFs require OCR before upload.")
            save_file(job.course,job.topic,filename,raw)
            return {**engine.ingest(job.course,job.topic,filename,raw),"status":"indexed"}
        if job.task == "interview":
            source = engine.collection(job.course,job.topic or None)
            cards = [c for c in source if c["origin"] == "starter"] or source
            if not cards:
                raise ValueError("There are no materials for that interview topic.")
            import secrets
            focus = focus_for(job.query, {c["topic"] for c in cards})
            card = secrets.choice([c for c in cards if c["topic"] in focus] or cards)
            return {"prompt":f"You're interviewing for {job.query or 'your target role'}. Explain {card['title']} in your own words and give one practical use.",
                    "reference":engine.refs(card)}
        if job.task == "plan":
            available = list(dict.fromkeys(c["topic"] for c in engine.collection(job.course)))
            focus = focus_for(job.query,available)
            if job.topic in available:
                focus.setdefault(job.topic,"Practice stating the tradeoffs and walking through one real use case.")
            by_topic = {x["topic"]:x["score"] for x in job.results}
            candidates = list(dict.fromkeys([*by_topic,*focus]))
            if not candidates and available:
                candidates = available[:1]
            priority = [{"topic":t,"score":by_topic.get(t)} for t in candidates]
            def urgency(x):
                return 0 if x["score"] is not None and x["score"] < 65 else (1 if x["topic"] in focus else 2)
            priority.sort(key=lambda x:(urgency(x),x["score"] if x["score"] is not None else 0))
            priority = priority[:3]
            if engine.MODE != "offline":
                result = engine.chat("Choose a study sequence, prioritizing any topic with a score below 65. Return JSON with order: an array of the exact topics offered. Do not generate new topics.",
                                     {"target_role":job.query,"topics":priority})
                proposed = result.get("order",[])
                if isinstance(proposed,list) and all(isinstance(x,str) for x in proposed):
                    rank = {name:i for i,name in enumerate(proposed)}
                    priority.sort(key=lambda x:(urgency(x),rank.get(x["topic"],100)))
            return {"steps":[{"topic":x["topic"],"score":x["score"],"minutes":35 if x["score"] is None or x["score"] < 65 else 20,
                              "action":focus.get(x["topic"]) or f"Read two course notes on {x['topic']}, explain one example aloud, then take a short quiz."}
                             for x in priority]}
    except (ValueError, UnicodeError, ImportError) as e:
        raise HTTPException(422, str(e) if not isinstance(e,ImportError) else "Install PDF support before uploading PDFs.") from e
    except Exception as e:
        from pypdf.errors import PdfReadError
        if isinstance(e,PdfReadError):
            raise HTTPException(422,"PDF could not be read.") from e
        import logging
        logging.getLogger("eduleem").error("AI job failed: %s (%s)",job.task,type(e).__name__)
        raise HTTPException(503,"AI processing is temporarily unavailable. Check the configured provider.") from e
    raise HTTPException(400,"Unknown job.")

