"""Resolve explicitly configured Google Secret Manager references using workload identity."""
import os


def load_secrets():
    names = ("DATABASE_URL", "AI_INTERNAL_TOKEN", "TRAINER_EMAIL", "TRAINER_PASSWORD", "GEMINI_API_KEY")
    references = {name: os.environ[name + "_SECRET"] for name in names if os.getenv(name + "_SECRET")}
    if not references:
        return
    from google.cloud import secretmanager
    with secretmanager.SecretManagerServiceClient() as client:
        for name, reference in references.items():
            secret = client.access_secret_version(request={"name": reference})
            os.environ[name] = secret.payload.data.decode("utf-8")
