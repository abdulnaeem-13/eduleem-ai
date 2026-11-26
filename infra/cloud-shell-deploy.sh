#!/usr/bin/env bash
# Run from the project root in Google Cloud Shell. See docs/GCP-BUDGET.md first.
set -euo pipefail
umask 077
PROJECT_ID="${1:?Usage: bash infra/cloud-shell-deploy.sh PROJECT-ID --create}"
[[ "${2:-}" == --create ]] || { echo 'Read docs/GCP-BUDGET.md; --create provisions billable resources.'; exit 1; }
[[ "$PROJECT_ID" =~ ^[a-z][a-z0-9-]{4,61}[a-z0-9]$ ]] || exit 1
PREFIX=eduleem-demo
REGION=us-central1
ZONE=us-central1-a
BUCKET="$PROJECT_ID-$PREFIX"
TAG="demo-$(date -u +%Y%m%d%H%M%S)"
REGISTRY="$REGION-docker.pkg.dev/$PROJECT_ID/$PREFIX"
[[ -f backend/Dockerfile.api && -f infra/render-budget.py ]] || { echo 'Run from the eduleem-ai directory.'; exit 1; }
[[ ! -e .deployment-state/state.json ]] || { echo 'Deployment state exists. Use the guide to inspect or clean up; do not provision a second cluster.'; exit 1; }
bash infra/cloud-shell-preflight.sh "$PROJECT_ID"
billing_enabled=$(gcloud billing projects describe "$PROJECT_ID" --format='value(billingEnabled)')
[[ "${billing_enabled,,}" == true ]] || { echo 'Link an active billing account first.'; exit 1; }
echo 'Before continuing: Console Billing must still say Free trial; budget alerts must be configured.'
read -r -p 'Type TRIAL-20 to confirm the $20 short-demo plan and trial status: ' confirmation
[[ "$confirmation" == TRIAL-20 ]] || exit 1
read -r -p 'AI Studio key project is Free tier (type FREE, or press Enter for offline mode): ' tier
GEMINI_MODEL=''
if [[ "$tier" == FREE ]]; then
  read -r -p 'Model ID shown as free and available in your AI Studio project: ' GEMINI_MODEL
  [[ "$GEMINI_MODEL" =~ ^[a-zA-Z0-9._-]+$ ]] || { echo 'Invalid model ID'; exit 1; }
elif [[ -n "$tier" ]]; then
  echo 'Free-tier status unconfirmed; stop and check AI Studio.'; exit 1
fi
read -r -p 'Trainer email: ' trainer_email
[[ "$trainer_email" == *@*.* ]] || { echo 'Enter a valid trainer email.'; exit 1; }
read -r -s -p 'Trainer password (at least 12 characters): ' trainer_password; echo
[[ ${#trainer_password} -ge 12 ]] || exit 1
temp_secrets=$(mktemp -d)
trap 'rm -f "$temp_secrets"/*; rmdir "$temp_secrets"' EXIT
printf '%s' "$trainer_email" > "$temp_secrets/trainer-email"
printf '%s' "$trainer_password" > "$temp_secrets/trainer-password"
unset trainer_password
if [[ -n "$GEMINI_MODEL" ]]; then
  read -r -s -p 'Gemini API key (hidden; never paste it in chat): ' gemini_key; echo
  [[ -n "$gemini_key" ]] || exit 1
  printf '%s' "$gemini_key" > "$temp_secrets/gemini-key"
  unset gemini_key
  python3 infra/verify-gemini.py "$temp_secrets/gemini-key" "$GEMINI_MODEL"
fi
python3 - "$temp_secrets" <<'PY'
from pathlib import Path
import secrets, sys
folder = Path(sys.argv[1])
password = secrets.token_hex(32)
(folder / 'db-password').write_text(password)
(folder / 'database-url').write_text(f'postgresql://eduleem:{password}@postgres:5432/eduleem')
(folder / 'internal-token').write_text(secrets.token_hex(32))
PY
gcloud services enable container.googleapis.com compute.googleapis.com artifactregistry.googleapis.com \
  storage.googleapis.com secretmanager.googleapis.com iam.googleapis.com logging.googleapis.com \
  monitoring.googleapis.com --project="$PROJECT_ID" --quiet
# Collision checks happen after APIs are enabled, before creating dedicated resources.
if gcloud container clusters describe "$PREFIX" --zone="$ZONE" --project="$PROJECT_ID" >/dev/null 2>&1 ||
   gcloud artifacts repositories describe "$PREFIX" --location="$REGION" --project="$PROJECT_ID" >/dev/null 2>&1 ||
   gcloud storage buckets describe "gs://$BUCKET" --project="$PROJECT_ID" >/dev/null 2>&1 ||
   gcloud compute networks describe "$PREFIX" --project="$PROJECT_ID" >/dev/null 2>&1; then
  echo 'An eduleem-demo resource already exists. Inspect it before proceeding.'; exit 1
fi
for name in api ai node; do
  if gcloud iam service-accounts describe "$PREFIX-$name@$PROJECT_ID.iam.gserviceaccount.com" --project="$PROJECT_ID" >/dev/null 2>&1; then
    echo 'A deployment service account already exists. Inspect it first.'; exit 1
  fi
done
for name in database-url internal-token trainer-email trainer-password db-password gemini-key; do
  if gcloud secrets describe "$PREFIX-$name" --project="$PROJECT_ID" >/dev/null 2>&1; then
    echo 'A deployment secret already exists. Inspect it first.'; exit 1
  fi
done
mkdir -p .deployment-state
python3 - "$PROJECT_ID" "$PREFIX" "$BUCKET" "$TAG" <<'PY'
from pathlib import Path
import json, sys, datetime
project, prefix, bucket, tag = sys.argv[1:]
Path('.deployment-state/state.json').write_text(json.dumps(dict(project=project, prefix=prefix,
    bucket=bucket, tag=tag, zone='us-central1-a', region='us-central1',
    started=datetime.datetime.now(datetime.timezone.utc).isoformat()), indent=2))
PY
echo 'If any following command fails, resources may exist and keep consuming credit. Use cleanup after inspecting the error.'
gcloud artifacts repositories create "$PREFIX" --repository-format=docker --location="$REGION" --project="$PROJECT_ID" --quiet
gcloud auth configure-docker "$REGION-docker.pkg.dev" --quiet
for component in frontend api ai; do
  dockerfile="backend/Dockerfile.$component"
  [[ "$component" != frontend ]] || dockerfile=frontend/Dockerfile
  docker build -f "$dockerfile" -t "$REGISTRY/eduleem-$component:$TAG" .
  docker push "$REGISTRY/eduleem-$component:$TAG"
done
gcloud storage buckets create "gs://$BUCKET" --location="$REGION" --uniform-bucket-level-access --public-access-prevention --soft-delete-duration=0 --project="$PROJECT_ID" --quiet
for name in api ai node; do
  gcloud iam service-accounts create "$PREFIX-$name" --project="$PROJECT_ID" --quiet
done
NODE_SA="$PREFIX-node@$PROJECT_ID.iam.gserviceaccount.com"
gcloud projects add-iam-policy-binding "$PROJECT_ID" --member="serviceAccount:$NODE_SA" \
  --role=roles/container.defaultNodeServiceAccount --condition=None --quiet >/dev/null
gcloud artifacts repositories add-iam-policy-binding "$PREFIX" --location="$REGION" --project="$PROJECT_ID" \
  --member="serviceAccount:$NODE_SA" --role=roles/artifactregistry.reader --quiet >/dev/null
for file in "$temp_secrets"/*; do
  name=$(basename "$file")
  gcloud secrets create "$PREFIX-$name" --data-file="$file" --replication-policy=user-managed \
    --locations="$REGION" --project="$PROJECT_ID" --quiet
done
for account in api ai; do
  SA="$PREFIX-$account@$PROJECT_ID.iam.gserviceaccount.com"
  names=(database-url internal-token)
  if [[ "$account" == api ]]; then names+=(trainer-email trainer-password); fi
  if [[ "$account" == ai && -n "$GEMINI_MODEL" ]]; then names+=(gemini-key); fi
  for name in "${names[@]}"; do
    gcloud secrets add-iam-policy-binding "$PREFIX-$name" --project="$PROJECT_ID" \
      --member="serviceAccount:$SA" --role=roles/secretmanager.secretAccessor --quiet >/dev/null
  done
done
gcloud storage buckets add-iam-policy-binding "gs://$BUCKET" --project="$PROJECT_ID" \
  --member="serviceAccount:$PREFIX-ai@$PROJECT_ID.iam.gserviceaccount.com" \
  --role=roles/storage.objectCreator --quiet >/dev/null
gcloud compute networks create "$PREFIX" --subnet-mode=custom --project="$PROJECT_ID" --quiet
gcloud compute networks subnets create "$PREFIX" --network="$PREFIX" --region="$REGION" \
  --range=10.10.0.0/24 --secondary-range=pods=10.20.0.0/16,services=10.30.0.0/20 --project="$PROJECT_ID" --quiet
gcloud container clusters create "$PREFIX" --zone="$ZONE" --project="$PROJECT_ID" \
  --num-nodes=1 --machine-type=e2-standard-2 --disk-type=pd-standard --disk-size=30 \
  --network="$PREFIX" --subnetwork="$PREFIX" --enable-ip-alias \
  --cluster-secondary-range-name=pods --services-secondary-range-name=services \
  --workload-pool="$PROJECT_ID.svc.id.goog" --workload-metadata=GKE_METADATA \
  --service-account="$NODE_SA" --scopes=cloud-platform --enable-network-policy \
  --release-channel=regular --max-surge-upgrade=0 --max-unavailable-upgrade=1 \
  --logging=SYSTEM,WORKLOAD --monitoring=SYSTEM --quiet
gcloud container clusters get-credentials "$PREFIX" --zone="$ZONE" --project="$PROJECT_ID"
for account in api ai; do
  gcloud iam service-accounts add-iam-policy-binding "$PREFIX-$account@$PROJECT_ID.iam.gserviceaccount.com" --project="$PROJECT_ID" \
    --member="serviceAccount:$PROJECT_ID.svc.id.goog[eduleem/$account]" \
    --role=roles/iam.workloadIdentityUser --quiet >/dev/null
done
render_args=(--project "$PROJECT_ID" --bucket "$BUCKET" --tag "$TAG" --prefix "$PREFIX")
if [[ -n "$GEMINI_MODEL" ]]; then render_args+=(--gemini-model "$GEMINI_MODEL"); fi
python3 infra/render-budget.py "${render_args[@]}"
kubectl create namespace eduleem
kubectl -n eduleem create secret generic postgres-password --from-file="password=$temp_secrets/db-password"
kubectl apply -f infra/.generated/budget/app.yaml
kubectl -n eduleem rollout status deployment/postgres --timeout=5m
kubectl apply -f infra/.generated/budget/bootstrap.yaml
job_name=$(python3 -c 'import json; print(json.load(open("infra/.generated/budget/bootstrap.yaml"))["metadata"]["name"])')
kubectl -n eduleem wait --for=condition=complete "job/$job_name" --timeout=5m
for component in api ai frontend; do kubectl -n eduleem rollout status "deployment/$component" --timeout=5m; done
echo 'Deployment ready. Keep the following command running; open Cloud Shell Web preview on port 8080.'
echo 'kubectl -n eduleem port-forward --address=0.0.0.0 service/frontend 8080:8080'
echo 'After your short demonstration: bash infra/cloud-shell-cleanup.sh --delete-demo-data'
