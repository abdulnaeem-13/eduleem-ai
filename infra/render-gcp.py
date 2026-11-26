"""Render GKE manifests without contacting Google Cloud or printing secrets."""
import argparse
import json
import re
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("--project",required=True)
parser.add_argument("--region",default="us-central1")
parser.add_argument("--repository",default="eduleem")
parser.add_argument("--tag",required=True)
parser.add_argument("--sql-instance",required=True,help="project:region:instance")
parser.add_argument("--bucket",required=True)
parser.add_argument("--chat-model",required=True)
parser.add_argument("--embedding-model",default="gemini-embedding-001")
parser.add_argument("--hostname",help="Optional DNS hostname for a Google-managed HTTPS certificate.")
parser.add_argument("--output",type=Path,default=Path("infra/.generated/gcp"))
args = parser.parse_args()
for name in ("project","region","repository","tag","bucket","chat_model","embedding_model"):
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._-]*",getattr(args,name)):
        parser.error("Invalid value for " + name)
if not re.fullmatch(r"[a-z0-9-]+:[a-z0-9-]+:[a-z0-9-]+",args.sql_instance):
    parser.error("SQL instance must have project:region:instance format")
if args.hostname and not re.fullmatch(r"[a-zA-Z0-9.-]+",args.hostname):
    parser.error("Invalid DNS hostname")
namespace = "eduleem"
registry = f"{args.region}-docker.pkg.dev/{args.project}/{args.repository}"
secret = lambda name: f"projects/{args.project}/secrets/{name}/versions/latest"
common_env = {"GOOGLE_CLOUD_PROJECT":args.project,"GOOGLE_CLOUD_LOCATION":args.region,
              "DATABASE_URL_SECRET":secret("eduleem-database-url"),
              "AI_INTERNAL_TOKEN_SECRET":secret("eduleem-internal-token")}
ai_env = {**common_env,"AI_PROVIDER":"gcp","SEARCH_PROVIDER":"gcp","GCS_BUCKET":args.bucket,
          "GCP_CHAT_MODEL":args.chat_model,"GCP_EMBEDDING_MODEL":args.embedding_model}
api_env = {**common_env,"AI_SERVICE_URL":"http://ai:8001","DEMO_MODE":"0","COOKIE_SECURE":"1",
           "TRAINER_EMAIL_SECRET":secret("eduleem-trainer-email"),
           "TRAINER_PASSWORD_SECRET":secret("eduleem-trainer-password")}


def resource(kind,name,spec=None,api="v1",**extra):
    item = {"apiVersion":api,"kind":kind,"metadata":{"name":name,"namespace":namespace},**extra}
    if spec is not None:
        item["spec"] = spec
    return item


def proxy():
    # A native sidecar exits automatically when a bootstrap Job completes.
    return {"name":"cloud-sql-proxy","image":"gcr.io/cloud-sql-connectors/cloud-sql-proxy:2.20.0",
            "restartPolicy":"Always","args":["--structured-logs","--address=127.0.0.1","--port=5432",args.sql_instance],
            "securityContext":{"runAsNonRoot":True,"allowPrivilegeEscalation":False,
                               "capabilities":{"drop":["ALL"]}},
            "resources":{"requests":{"cpu":"50m","memory":"64Mi"},"limits":{"memory":"256Mi"}},
            "startupProbe":{"tcpSocket":{"port":5432},"periodSeconds":2,"failureThreshold":60}}


def pod(name,env,command=None):
    port = {"api":8000,"ai":8001,"frontend":8080}[name]
    container = {"name":name,"image":f"{registry}/eduleem-{name}:{args.tag}",
                 "ports":[{"name":"http","containerPort":port}],
                 "resources":{"requests":{"cpu":"100m","memory":"256Mi"},"limits":{"cpu":"1","memory":"768Mi"}},
                 "securityContext":{"allowPrivilegeEscalation":False,"capabilities":{"drop":["ALL"]}}}
    if env:
        container["env"]=[{"name":k,"value":v} for k,v in env.items()]
    if command:
        container["command"] = command
    else:
        for probe,path in (("livenessProbe","live"),("readinessProbe","ready"),("startupProbe","live")):
            container[probe] = {"httpGet":{"path":f"/health/{path}","port":"http"},"periodSeconds":5,
                                "timeoutSeconds":3,"failureThreshold":36 if probe=="startupProbe" else 3}
    result = {"containers":[container],"automountServiceAccountToken":False,
              "securityContext":{"runAsNonRoot":True,"runAsUser":101 if name=="frontend" else 10001,
                                 "runAsGroup":101 if name=="frontend" else 10001,
                                 "seccompProfile":{"type":"RuntimeDefault"}}}
    if name != "frontend":
        result.update(serviceAccountName=name,initContainers=[proxy()])
    return result


items = [{"apiVersion":"v1","kind":"Namespace","metadata":{"name":namespace}}]
for name in ("api","ai"):
    account = resource("ServiceAccount",name)
    account["metadata"]["annotations"]={"iam.gke.io/gcp-service-account":f"eduleem-{name}@{args.project}.iam.gserviceaccount.com"}
    items.append(account)
for name,env in (("frontend",{}),("api",api_env),("ai",ai_env)):
    items.append(resource("Deployment",name,{"replicas":1,"selector":{"matchLabels":{"app":name}},
                  "template":{"metadata":{"labels":{"app":name}},"spec":pod(name,env)}},api="apps/v1"))
    svc = resource("Service",name,{"type":"NodePort" if name=="frontend" and args.hostname else "ClusterIP",
                  "selector":{"app":name},"ports":[{"name":"http","port":{"frontend":8080,"api":8000,"ai":8001}[name],"targetPort":"http"}]})
    if name=="frontend" and args.hostname:
        svc["metadata"]["annotations"]={"cloud.google.com/backend-config":'{"default":"eduleem-web"}'}
    items.append(svc)
items.append(resource("NetworkPolicy","internal-ai",{
    "podSelector":{"matchLabels":{"app":"ai"}},"policyTypes":["Ingress"],
    "ingress":[{"from":[{"podSelector":{"matchLabels":{"app":"api"}}}],"ports":[{"protocol":"TCP","port":8001}]}]},
    api="networking.k8s.io/v1"))
if args.hostname:
    items.append(resource("BackendConfig","eduleem-web",{"timeoutSec":150,"healthCheck":{
        "checkIntervalSec":10,"timeoutSec":5,"type":"HTTP","requestPath":"/health/ready","port":8080}},api="cloud.google.com/v1"))
    items.append(resource("ManagedCertificate","eduleem-web",{"domains":[args.hostname]},api="networking.gke.io/v1"))
    ingress = resource("Ingress","eduleem-web",{"rules":[{"host":args.hostname,"http":{"paths":[
        {"path":"/","pathType":"Prefix","backend":{"service":{"name":"frontend","port":{"number":8080}}}}]}}]},
        api="networking.k8s.io/v1")
    ingress["metadata"]["annotations"]={"kubernetes.io/ingress.class":"gce","networking.gke.io/managed-certificates":"eduleem-web"}
    items.append(ingress)
job_name = "eduleem-bootstrap-" + re.sub("[^a-z0-9-]","-",args.tag.lower())[:30].strip("-")
bootstrap = pod("ai",ai_env,["python","-c",
    "from cloud_secrets import load_secrets; load_secrets(); from storage import init; init(); "
    "from learning import CURRICULUM, seed_for; from gcp import write_chunks; "
    "[write_chunks(seed_for(course)) for course in CURRICULUM]; print('Course vectors indexed')"])
bootstrap["restartPolicy"] = "Never"
job = resource("Job",job_name,{"backoffLimit":2,"activeDeadlineSeconds":1800,"ttlSecondsAfterFinished":86400,
    "template":{"spec":bootstrap}},api="batch/v1")
args.output.mkdir(parents=True,exist_ok=True)
(args.output/"app.yaml").write_text(json.dumps({"apiVersion":"v1","kind":"List","items":items},indent=2),encoding="utf-8")
(args.output/"bootstrap.yaml").write_text(json.dumps(job,indent=2),encoding="utf-8")
print(f"Rendered {args.output / 'app.yaml'} and {args.output / 'bootstrap.yaml'}")
print(f"Bootstrap job: {job_name}")
