"""Public API and same-origin session authentication."""
import hashlib
import hmac
import json
import logging
import os
import re
import secrets
import time
from contextlib import asynccontextmanager
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from fastapi import Cookie, Depends, FastAPI, HTTPException, Request as WebRequest, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from cloud_secrets import load_secrets
load_secrets()
from learning import CURRICULUM, words
from storage import db, init, one, rows

AI = os.getenv("AI_SERVICE_URL","http://127.0.0.1:8001")
TOKEN = os.getenv("AI_INTERNAL_TOKEN","local-development-only")
DEMO = os.getenv("DEMO_MODE") == "1"
COOKIE = "eduleem_session"
SESSION_AGE = 12 * 3600
LEVELS = ("Beginner","Intermediate","Advanced")


def encoded(password, salt=None):
    salt = salt or secrets.token_hex(16)
    value = hashlib.scrypt(password.encode(),salt=bytes.fromhex(salt),n=16384,r=8,p=1,dklen=32)
    return f"{salt}:{value.hex()}"


DUMMY = encoded(secrets.token_hex(24))


def create_person(conn, email, name, password, role, course, level, cohort="November cohort"):
    user = dict(id=secrets.token_hex(16), email=email.lower(), name=name, password=encoded(password), role=role,
                course=course, level=level, cohort=cohort)
    conn.execute("INSERT INTO people VALUES (?,?,?,?,?,?,?,?)", tuple(user.values()))
    return user


def seed():
    with db() as conn:
        owner = os.getenv("TRAINER_EMAIL") or ("trainer@eduleem.test" if DEMO else "")
        pw = os.getenv("TRAINER_PASSWORD") or ("TrainerDemo2026!" if DEMO else "")
        if owner and len(pw) >= 10 and not one(conn,"SELECT id FROM people WHERE email=?",owner.lower()):
            create_person(conn,owner,"Priya Sharma",pw,"trainer","Google Cloud Administrator","Advanced")
        if DEMO and not one(conn,"SELECT id FROM people WHERE email=?","student@eduleem.test"):
            user = create_person(conn,"student@eduleem.test","Aarav Patel","StudentDemo2026!","student","Google Cloud Administrator","Intermediate")
            for delta, topic, score in [(6,"Identity and Governance",80),(4,"Storage and Recovery",70),(1,"GCP Networking",45)]:
                conn.execute("INSERT INTO attempts VALUES (?,?,?,?,?,?,?)",(secrets.token_hex(16),user["id"],user["course"],topic,score,"[]",int(time.time())-delta*86400))


@asynccontextmanager
async def startup(_app):
    init()
    seed()
    yield


app = FastAPI(title="Eduleem API", lifespan=startup)


@app.middleware("http")
async def body_limit(request: WebRequest, call_next):
    size = request.headers.get("content-length")
    if size and (not size.isdecimal() or int(size) > 7_100_000):
        return Response(status_code=413)
    result = await call_next(request)
    if request.url.path.startswith("/api"):
        result.headers["Cache-Control"] = "no-store"
    result.headers["X-Content-Type-Options"] = "nosniff"
    result.headers["X-Frame-Options"] = "DENY"
    return result


def user_payload(person):
    return {k:person[k] for k in ("id","name","email","role","course","level","cohort")}


def digest(s):
    return hashlib.sha256(s.encode()).hexdigest()


def signed_in(eduleem_session: str | None = Cookie(default=None)):
    if eduleem_session and len(eduleem_session) <= 100:
        with db() as conn:
            person = one(conn,"SELECT p.* FROM people p JOIN sessions s ON p.id=s.owner WHERE s.token=? AND s.expiry>?",
                         digest(eduleem_session),int(time.time()))
        if person:
            return person
    raise HTTPException(401,"Sign in to continue.")


def trainer(person=Depends(signed_in)):
    if person["role"] != "trainer":
        raise HTTPException(403,"Trainer access is required.")
    return person


def student(person=Depends(signed_in)):
    if person["role"] != "student":
        raise HTTPException(403,"Student access is required.")
    return person


def session(person, response):
    secret = secrets.token_urlsafe(32)
    with db() as conn:
        conn.execute("DELETE FROM sessions WHERE expiry<=?",(int(time.time()),))
        conn.execute("INSERT INTO sessions VALUES (?,?,?)",(digest(secret),person["id"],int(time.time())+SESSION_AGE))
    response.set_cookie(COOKIE,secret,httponly=True,secure=os.getenv("COOKIE_SECURE")=="1",samesite="strict",max_age=SESSION_AGE)
    return user_payload(person)


def job(task, course, **kwargs):
    req = Request(AI+"/jobs",json.dumps({"task":task,"course":course,**kwargs}).encode(),
                  {"Content-Type":"application/json","X-Internal-Token":TOKEN},method="POST")
    try:
        with urlopen(req,timeout=125) as reply:
            return json.load(reply)
    except HTTPError as e:
        if e.code == 422:
            msg = json.load(e).get("detail","AI input could not be processed.")
            raise HTTPException(422,msg if isinstance(msg,str) else "AI input could not be processed.") from e
        logging.getLogger("eduleem").warning("Engine request %s returned %s",task,e.code)
    except (OSError,ValueError):
        logging.getLogger("eduleem").warning("Engine request failed: %s",task)
    raise HTTPException(503,"The learning engine is unavailable. Try again shortly.")


class Login(BaseModel):
    email: str = Field(min_length=3,max_length=254)
    password: str = Field(min_length=1,max_length=128)


class Profile(BaseModel):
    course: str
    level: str
    name: str = Field(min_length=2,max_length=100)


class Register(Login, Profile):
    password: str = Field(min_length=10,max_length=128)


class Ask(BaseModel):
    query: str = Field(min_length=2,max_length=1000)


class Quiz(BaseModel):
    topic: str = Field(max_length=100)
    count: int = Field(default=10,ge=1,le=10)
    style: str = "multiple-choice"


class Answers(BaseModel):
    answers: list[int] = Field(min_length=1,max_length=10)


class Career(BaseModel):
    role: str = Field(default="",max_length=80)
    topic: str = Field(default="",max_length=100)


class Reply(BaseModel):
    answer: str = Field(min_length=15,max_length=3500)


class Upload(BaseModel):
    course: str
    topic: str = Field(min_length=2,max_length=100)
    file: str = Field(min_length=3,max_length=180)
    data: str = Field(min_length=4,max_length=7_000_000)


@app.get("/health/live")
def live():
    return {"status":"ok"}


@app.get("/health/ready")
def ready():
    try:
        with db() as conn:
            conn.execute("SELECT 1").fetchone()
    except Exception as e:
        raise HTTPException(503,"Database unavailable.") from e
    return {"status":"ready"}


@app.get("/api/config")
def config():
    return {"courses":list(CURRICULUM),"levels":LEVELS,"demo":DEMO}


@app.post("/api/register",status_code=201)
def register(payload:Register, response:Response):
    email = payload.email.strip().lower()
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+",email):
        raise HTTPException(422,"Enter a valid email address.")
    check_profile(payload)
    try:
        with db() as conn:
            if one(conn,"SELECT id FROM people WHERE email=?",email):
                raise HTTPException(409,"An account with that email already exists.")
            person = create_person(conn,email,payload.name.strip(),payload.password,"student",payload.course,payload.level)
    except Exception as e:
        if type(e).__name__ == "IntegrityError":
            raise HTTPException(409,"An account with that email already exists.") from e
        raise
    return session(person,response)


@app.post("/api/login")
def login(payload:Login,response:Response):
    with db() as conn:
        person = one(conn,"SELECT * FROM people WHERE email=?",payload.email.strip().lower())
    stored = person["password"] if person else DUMMY
    valid = hmac.compare_digest(encoded(payload.password,stored.split(":")[0]),stored)
    if not valid or not person:
        raise HTTPException(401,"Email or password is incorrect.")
    return session(person,response)


@app.post("/api/logout")
def logout(response:Response, eduleem_session: str | None = Cookie(default=None)):
    if eduleem_session:
        with db() as conn:
            conn.execute("DELETE FROM sessions WHERE token=?",(digest(eduleem_session),))
    response.delete_cookie(COOKIE,secure=os.getenv("COOKIE_SECURE")=="1",httponly=True,samesite="strict")
    return {"ok":True}


@app.get("/api/me")
def me(person=Depends(signed_in)):
    return user_payload(person)


def check_profile(payload):
    if payload.course not in CURRICULUM or payload.level not in LEVELS or len(payload.name.strip())<2:
        raise HTTPException(422,"Choose a valid program, skill level and name.")


@app.put("/api/me")
def update(payload:Profile, person=Depends(student)):
    check_profile(payload)
    with db() as conn:
        conn.execute("UPDATE people SET name=?,course=?,level=? WHERE id=?",
                     (payload.name.strip(),payload.course,payload.level,person["id"]))
    return user_payload({**person,**payload.model_dump(),"name":payload.name.strip()})


def stats(attempts, topics):
    grouped = {}
    for row in attempts:
        grouped.setdefault(row["topic"],[]).append(row["score"])
    performance = [{"topic":k,"score":round(sum(v)/len(v)),"attempts":len(v)} for k,v in grouped.items()]
    performance.sort(key=lambda x:x["score"])
    return {"attempts":len(attempts),"average":round(sum(a["score"] for a in attempts)/len(attempts)) if attempts else None,
            "progress":round(100 * len(set(topics)&set(grouped)) / max(1,len(topics))),
            "mastered":sum(x["score"]>=80 for x in performance),"topics":performance,
            "weak":[x for x in performance if x["score"]<65],"strong":[x for x in performance if x["score"]>=80],
            "recent":[{k:r[k] for k in ("topic","score","created")} for r in attempts[:6]]}


def history(person):
    with db() as conn:
        return rows(conn,"SELECT topic,score,created FROM attempts WHERE owner=? AND course=? ORDER BY created DESC,id DESC",
                    person["id"],person["course"])


@app.get("/api/dashboard")
def dashboard(person=Depends(student)):
    available = job("topics",person["course"])
    return {**stats(history(person),available["topics"]),"available":available["topics"],"provider":available["provider"]}


@app.post("/api/tutor")
def tutor(payload:Ask,person=Depends(student)):
    return job("tutor",person["course"],query=payload.query.strip())


@app.post("/api/quizzes",status_code=201)
def quiz(payload:Quiz,person=Depends(student)):
    if payload.style not in ("multiple-choice","scenario"):
        raise HTTPException(422,"Choose a supported assessment format.")
    questions = job("quiz",person["course"],topic=payload.topic,count=payload.count,style=payload.style)["questions"]
    qid = secrets.token_hex(16)
    topic = payload.topic or "Mixed topics"
    with db() as conn:
        conn.execute("INSERT INTO quizzes VALUES (?,?,?,?,?)",(qid,person["id"],person["course"],topic,json.dumps(questions)))
    return {"id":qid,"topic":topic,"questions":[{"prompt":q["prompt"],"options":q["options"]} for q in questions]}


@app.post("/api/quizzes/{qid}/submit")
def submit(qid:str,payload:Answers,person=Depends(student)):
    try:
        with db() as conn:
            quiz = one(conn,"SELECT * FROM quizzes WHERE id=? AND owner=? AND course=?", qid,person["id"],person["course"])
            if not quiz:
                raise HTTPException(404,"Assessment not found.")
            if one(conn,"SELECT id FROM attempts WHERE id=?",qid):
                raise HTTPException(409,"This assessment has already been submitted.")
            questions = json.loads(quiz["questions"])
            if len(payload.answers)!=len(questions) or any(i not in range(4) for i in payload.answers):
                raise HTTPException(422,"Choose one option for every question.")
            review = [{**q,"selected":selected,"is_correct":selected==q["correct"]} for q,selected in zip(questions,payload.answers)]
            points = sum(r["is_correct"] for r in review)
            score = round(100*points/len(review))
            conn.execute("INSERT INTO attempts VALUES (?,?,?,?,?,?,?)",
                         (qid,person["id"],person["course"],quiz["topic"],score,json.dumps(review),int(time.time())))
    except Exception as e:
        if type(e).__name__ == "IntegrityError":
            raise HTTPException(409,"This assessment has already been submitted.") from e
        raise
    return {"score":score,"points":points,"total":len(review),"review":review,"topic":quiz["topic"]}


@app.post("/api/plan")
def plan(payload:Career,person=Depends(student)):
    performance = stats(history(person),[])["topics"]
    return job("plan",person["course"],results=performance[:60],query=payload.role or "your target role",topic=payload.topic)


@app.post("/api/interviews",status_code=201)
def new_interview(payload:Career,person=Depends(student)):
    answer = job("interview",person["course"],topic=payload.topic,query=payload.role)
    iid = secrets.token_hex(16)
    with db() as conn:
        conn.execute("INSERT INTO interviews VALUES (?,?,?,?,?,?)",
                     (iid,person["id"],person["course"],payload.topic,answer["prompt"],json.dumps(answer["reference"])))
    return {"id":iid,"prompt":answer["prompt"]}


@app.post("/api/interviews/{iid}/feedback")
def feedback(iid:str,payload:Reply,person=Depends(student)):
    with db() as conn:
        question = one(conn,"SELECT * FROM interviews WHERE id=? AND owner=? AND course=?", iid,person["id"],person["course"])
    if not question:
        raise HTTPException(404,"Interview question not found.")
    reference = json.loads(question["reference"])
    terms = words(reference["excerpt"]) - words(reference["title"])
    mentioned = terms & words(payload.answer)
    score = round(100*len(mentioned)/max(1,len(terms)))
    return {"score":score,"covered":sorted(mentioned),"missing":sorted(terms-mentioned)[:9],"reference":reference,
            "advice":"Use the reference to check accuracy. Structure your response as a definition, a practical example, and a reason for choosing the approach."}


@app.get("/api/trainer")
def oversight(course:str="",person=Depends(trainer)):
    if course and course not in CURRICULUM:
        raise HTTPException(422,"Unknown course.")
    with db() as conn:
        students = rows(conn,"SELECT id,name,email,course,level,cohort FROM people WHERE role=? ORDER BY name","student")
        records = rows(conn,"SELECT owner,course,topic,score,created FROM attempts ORDER BY created DESC")
    by_owner = {}
    for r in records:
        by_owner.setdefault((r["owner"],r["course"]),[]).append(r)
    availability = {}
    for s in students:
        if not course or s["course"] == course:
            if s["course"] not in availability:
                availability[s["course"]] = job("topics",s["course"])["topics"]
    out = [{**s,**stats(by_owner.get((s["id"],s["course"]),[]),availability[s["course"]])}
           for s in students if not course or s["course"]==course]
    return {"students":out,"needs_support":sum(bool(s["weak"]) for s in out),
            "average_progress":round(sum(s["progress"] for s in out)/len(out)) if out else 0}


@app.get("/api/trainer/{sid}/plan")
def review_plan(sid:str,person=Depends(trainer)):
    with db() as conn:
        learner = one(conn,"SELECT * FROM people WHERE id=? AND role=?",sid,"student")
    if not learner:
        raise HTTPException(404,"Student not found.")
    return job("plan",learner["course"],results=stats(history(learner),[])["topics"][:60])


@app.post("/api/materials",status_code=202)
def material(payload:Upload,person=Depends(trainer)):
    if payload.course not in CURRICULUM:
        raise HTTPException(422,"Unknown course.")
    return job("upload",payload.course,topic=payload.topic.strip(),file=payload.file,data=payload.data)


frontend = os.getenv("FRONTEND_DIST")
if frontend:
    app.mount("/", StaticFiles(directory=frontend,html=True),name="frontend")

