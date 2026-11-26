"""Run against a local demo or local Kubernetes port-forward: python tests/smoke.py [URL]."""
import base64
from http.cookiejar import CookieJar
import io
import json
import re
from pathlib import Path
import sys
from urllib.error import HTTPError
from urllib.request import build_opener, HTTPCookieProcessor, Request
from uuid import uuid4

base = (sys.argv[1] if len(sys.argv)>1 else "http://127.0.0.1:8000").rstrip("/")
course = "Google Cloud Administrator"
topic = "GCP Networking"
notes = json.loads((Path(__file__).resolve().parents[1]/"backend/curriculum.json").read_text(encoding="utf-8"))[course][topic]
email = f"smoke-{uuid4().hex[:8]}@eduleem.test"
password = "LocalSmokeOnly!"
student = build_opener(HTTPCookieProcessor(CookieJar()))
trainer = build_opener(HTTPCookieProcessor(CookieJar()))
anonymous = build_opener()


def call(client,path,body=None,status=200):
    req = Request(base+path, json.dumps(body).encode() if body is not None else None,
                  {"Content-Type":"application/json"} if body is not None else {})
    try:
        response = client.open(req,timeout=30)
    except HTTPError as exc:
        response = exc
    with response:
        got = response.read()
        assert response.code==status, (path, response.code, got[:250])
        return json.loads(got)


assert call(anonymous,"/health/ready")["status"] == "ready"
assert len(call(anonymous,"/api/config")["courses"]) == 7
call(anonymous,"/api/dashboard",status=401)
call(anonymous,"/api/login",{"email":email,"password":"wrong"},status=401)
assert call(student,"/api/register",{"name":"Smoke Student","email":email,"password":password,"course":course,"level":"Beginner","role":"trainer"},201)["role"] == "student"
call(student,"/api/logout",{})
call(student,"/api/login",{"email":email,"password":password})
assert call(student,"/api/dashboard")["attempts"] == 0
call(student,"/api/trainer",status=403)
answer = call(student,"/api/tutor",{"query":"Explain Google Cloud VPC networks"})
assert answer["grounded"] and "regional subnets" in answer["answer"] and answer["references"]
outside = call(student,"/api/tutor",{"query":"How do I bake a banana cake?"})
assert not outside["grounded"] and not outside["references"]

q = call(student,"/api/quizzes",{"topic":topic,"count":10,"style":"multiple-choice"},201)
assert len(q["questions"]) == 10
assert len({x["prompt"] for x in q["questions"]}) == 10
assert all(set(x)=={"prompt","options"} and len(x["options"])==4 for x in q["questions"])
keys = {}
for title, excerpt in notes:
    prompt = re.sub(re.escape(title),"___","Which concept matches this description? "+excerpt,flags=re.I)
    keys[prompt]=title
answers = [(x["options"].index(keys[x["prompt"]])+1)%4 for x in q["questions"]]
path = "/api/quizzes/"+q["id"]+"/submit"
call(student,path,{"answers":[0]},422)
review = call(student,path,{"answers":answers})
assert review["score"] == 0 and len(review["review"]) == 10
assert all(x["explanation"] and x["reference"]["source"] for x in review["review"])
call(student,path,{"answers":answers},409)
assert call(student,"/api/dashboard")["weak"][0]["topic"] == topic
assert call(student,"/api/plan",{})["steps"][0]["topic"] == topic
interview = call(student,"/api/interviews",{"role":"Google Cloud Administrator","topic":topic},201)
feedback = call(student,"/api/interviews/"+interview["id"]+"/feedback",{"answer":"This could help isolate and route network traffic in a private subnet."})
assert feedback["advice"] and feedback["reference"]

call(trainer,"/api/login",{"email":"trainer@eduleem.test","password":"TrainerDemo2026!"})
learners = call(trainer,"/api/trainer")["students"]
learner = next(s for s in learners if s["email"]==email)
assert learner["weak"][0]["score"] == 0
assert call(trainer,"/api/trainer/"+learner["id"]+"/plan")["steps"][0]["topic"] == topic
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject
writer = PdfWriter()
page = writer.add_blank_page(width=400,height=200)
font = DictionaryObject({NameObject("/Type"):NameObject("/Font"),NameObject("/Subtype"):NameObject("/Type1"),
                         NameObject("/BaseFont"):NameObject("/Helvetica")})
page[NameObject("/Resources")] = DictionaryObject({NameObject("/Font"):DictionaryObject({NameObject("/F"):font})})
stream = DecodedStreamObject()
stream.set_data(b"BT /F 12 Tf 16 150 Td (The Skylark Router forwards traffic for the Eduleem training lab.) Tj ET")
page[NameObject("/Contents")] = writer._add_object(stream)
buffer = io.BytesIO()
writer.write(buffer)
upload = {"course":course,"topic":topic,"file":"skylark-notes.pdf","data":base64.b64encode(buffer.getvalue()).decode()}
call(student,"/api/materials",upload,403)
assert call(trainer,"/api/materials",upload,202)["chunks"] == 1
cited = call(student,"/api/tutor",{"query":"Explain the Skylark Router"})
assert cited["grounded"] and cited["references"][0]["source"] == "skylark-notes.pdf" and cited["references"][0]["page"] == 1
call(trainer,"/api/materials",{**upload,"file":"not-supported.exe"},422)
other = build_opener(HTTPCookieProcessor(CookieJar()))
call(other,"/api/login",{"email":"student@eduleem.test","password":"StudentDemo2026!"})
call(other,path,{"answers":answers},404)
print("PASS: 7 courses, registration/login, roles, tutor grounding/refusal, 10-question quiz, grading, duplicate/owner protections, gaps, plans, career practice, trainer reporting, and PDF upload-to-citation.")

