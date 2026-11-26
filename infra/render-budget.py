"""Render the isolated, single-node GKE demonstration profile. No cloud calls."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--project", required=True)
parser.add_argument("--bucket", required=True)
parser.add_argument("--tag", required=True)
parser.add_argument("--prefix", default="eduleem-demo")
parser.add_argument("--region", default="us-central1")
parser.add_argument("--gemini-model", help="A model confirmed available on your AI Studio Free tier")
parser.add_argument("--output", type=Path, default=Path("infra/.generated/budget"))
args = parser.parse_args()
if not re.fullmatch(r"[a-z][a-z0-9-]{2,22}", args.prefix):
    parser.error("Prefix must be 3-23 lowercase letters, digits or hyphens")
if args.gemini_model and not re.fullmatch(r"[a-zA-Z0-9._-]+", args.gemini_model):
    parser.error("Invalid Gemini model ID")
subprocess.run([sys.executable, str(Path(__file__).with_name("render-gcp.py")),
    "--project", args.project, "--region", args.region, "--repository", args.prefix,
    "--bucket", args.bucket, "--tag", args.tag, "--sql-instance", f"{args.project}:{args.region}:unused",
    "--chat-model", "disabled", "--output", str(args.output)], check=True)
app = json.loads((args.output / "app.yaml").read_text())
job = json.loads((args.output / "bootstrap.yaml").read_text())


def configure_pod(pod, name):
    pod.pop("initContainers", None)  # No Cloud SQL proxy in this profile.
    pod["securityContext"]["fsGroup"] = 10001
    container = pod["containers"][0]
    for entry in container.get("env", []):
        if entry["name"].endswith("_SECRET"):
            entry["value"] = entry["value"].replace("/secrets/eduleem-", f"/secrets/{args.prefix}-")
    if name == "ai":
        env = {entry["name"]: entry["value"] for entry in container["env"]}
        env.pop("GCP_CHAT_MODEL", None)
        env.pop("GCP_EMBEDDING_MODEL", None)
        env.update(AI_PROVIDER="offline", EMBEDDING_PROVIDER="local")
        if args.gemini_model:
            env.update(AI_PROVIDER="gemini-api", GEMINI_MODEL=args.gemini_model,
                       GEMINI_FREE_TIER_CONFIRMED="1",
                       GEMINI_API_KEY_SECRET=f"projects/{args.project}/secrets/{args.prefix}-gemini-key/versions/latest")
        container["env"] = [{"name": key, "value": value} for key, value in env.items()]


for item in app["items"]:
    if item["kind"] == "ServiceAccount":
        item["metadata"]["annotations"]["iam.gke.io/gcp-service-account"] = (
            f"{args.prefix}-{item['metadata']['name']}@{args.project}.iam.gserviceaccount.com")
    if item["kind"] == "Deployment":
        configure_pod(item["spec"]["template"]["spec"], item["metadata"]["name"])
configure_pod(job["spec"]["template"]["spec"], "ai")
job["spec"]["template"]["metadata"] = {"labels": {"app": "ai"}}


def resource(kind, name, spec=None, api="v1", **extra):
    result = {"apiVersion": api, "kind": kind,
              "metadata": {"name": name, "namespace": "eduleem"}, **extra}
    if spec is not None:
        result["spec"] = spec
    return result


app["items"].extend([
    {"apiVersion": "storage.k8s.io/v1", "kind": "StorageClass",
     "metadata": {"name": args.prefix}, "provisioner": "pd.csi.storage.gke.io",
     "parameters": {"type": "pd-standard"}, "reclaimPolicy": "Delete",
     "volumeBindingMode": "WaitForFirstConsumer"},
    resource("PersistentVolumeClaim", "postgres-data", {"accessModes": ["ReadWriteOnce"],
        "storageClassName": args.prefix, "resources": {"requests": {"storage": "10Gi"}}}),
    resource("ConfigMap", "postgres-init", data={"01-vector.sql": "CREATE EXTENSION IF NOT EXISTS vector;\n"}),
    resource("Service", "postgres", {"type": "ClusterIP", "selector": {"app": "postgres"},
        "ports": [{"port": 5432, "targetPort": 5432}]}),
    resource("Deployment", "postgres", {"replicas": 1, "strategy": {"type": "Recreate"},
        "selector": {"matchLabels": {"app": "postgres"}}, "template": {
            "metadata": {"labels": {"app": "postgres"}}, "spec": {
                "automountServiceAccountToken": False,
                "containers": [{"name": "postgres", "image": "pgvector/pgvector:pg16",
                    "env": [{"name": "POSTGRES_DB", "value": "eduleem"},
                            {"name": "POSTGRES_USER", "value": "eduleem"},
                            {"name": "PGDATA", "value": "/var/lib/postgresql/data/pgdata"},
                            {"name": "POSTGRES_PASSWORD", "valueFrom": {"secretKeyRef": {
                                "name": "postgres-password", "key": "password"}}}],
                    "resources": {"requests": {"cpu": "100m", "memory": "256Mi"},
                                  "limits": {"cpu": "1", "memory": "1Gi"}},
                    "ports": [{"containerPort": 5432}],
                    "volumeMounts": [{"name": "data", "mountPath": "/var/lib/postgresql/data"},
                                     {"name": "init", "mountPath": "/docker-entrypoint-initdb.d"}],
                    "startupProbe": {"exec": {"command": ["pg_isready", "-U", "eduleem", "-d", "eduleem"]},
                                     "periodSeconds": 5, "failureThreshold": 60},
                    "readinessProbe": {"exec": {"command": ["pg_isready", "-U", "eduleem", "-d", "eduleem"]}, "periodSeconds": 5},
                    "livenessProbe": {"exec": {"command": ["pg_isready", "-U", "eduleem", "-d", "eduleem"]}, "periodSeconds": 10}}],
                "volumes": [{"name": "data", "persistentVolumeClaim": {"claimName": "postgres-data"}},
                            {"name": "init", "configMap": {"name": "postgres-init"}}]}}}, api="apps/v1"),
    resource("NetworkPolicy", "internal-postgres", {"podSelector": {"matchLabels": {"app": "postgres"}},
        "policyTypes": ["Ingress"], "ingress": [{"from": [
            {"podSelector": {"matchLabels": {"app": "api"}}},
            {"podSelector": {"matchLabels": {"app": "ai"}}}], "ports": [{"protocol": "TCP", "port": 5432}]}]},
        api="networking.k8s.io/v1")
])
(args.output / "app.yaml").write_text(json.dumps(app, indent=2), encoding="utf-8")
(args.output / "bootstrap.yaml").write_text(json.dumps(job, indent=2), encoding="utf-8")
print("Budget profile: local lexical vectors and PostgreSQL PVC. No Vertex AI calls.")
