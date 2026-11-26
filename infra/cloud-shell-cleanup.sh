#!/usr/bin/env bash
# Deletes ONLY this demonstration's resources and data. Requires local state.
set -euo pipefail
[[ "${1:-}" == --delete-demo-data ]] || { echo 'This removes demo accounts, uploads, database, images and cluster. Use --delete-demo-data after exporting anything needed.'; exit 1; }
[[ -f .deployment-state/state.json ]] || { echo 'No state file. Inspect Console resources; never guess deletion targets.'; exit 1; }
# Validate the state before using any value as a deletion target. Never source it as shell code.
python3 - <<'PY'
import json, re
state = json.load(open('.deployment-state/state.json'))
assert re.fullmatch(r'[a-z][a-z0-9-]{4,61}[a-z0-9]', state['project'])
assert state['prefix'] == 'eduleem-demo'
assert state['region'] == 'us-central1' and state['zone'] == 'us-central1-a'
assert state['bucket'] == state['project'] + '-eduleem-demo'
PY
PROJECT_ID=$(python3 -c 'import json; print(json.load(open(".deployment-state/state.json"))["project"])')
PREFIX=eduleem-demo
REGION=us-central1
ZONE=us-central1-a
BUCKET="$PROJECT_ID-$PREFIX"
echo "Deleting dedicated $PREFIX resources in $PROJECT_ID, including all demo data."
if gcloud container clusters describe "$PREFIX" --zone="$ZONE" --project="$PROJECT_ID" >/dev/null 2>&1; then
  gcloud container clusters get-credentials "$PREFIX" --zone="$ZONE" --project="$PROJECT_ID"
  kubectl delete namespace eduleem --ignore-not-found --wait=true --timeout=5m
  # Wait for the CSI disk deletion before removing its cluster/controller.
  for attempt in {1..36}; do
    remaining=$(kubectl get pv -o json | python3 -c 'import json,sys; print(sum(v.get("spec",{}).get("claimRef",{}).get("namespace")=="eduleem" for v in json.load(sys.stdin)["items"]))')
    [[ "$remaining" != 0 ]] || break
    sleep 5
  done
  [[ "$remaining" == 0 ]] || { echo 'Database disk deletion still pending. Inspect it before deleting the cluster.'; exit 1; }
  gcloud container clusters delete "$PREFIX" --zone="$ZONE" --project="$PROJECT_ID" --quiet
fi
if gcloud storage buckets describe "gs://$BUCKET" --project="$PROJECT_ID" >/dev/null 2>&1; then
  gcloud storage rm --recursive "gs://$BUCKET" --project="$PROJECT_ID" --quiet
fi
if gcloud artifacts repositories describe "$PREFIX" --location="$REGION" --project="$PROJECT_ID" >/dev/null 2>&1; then
  gcloud artifacts repositories delete "$PREFIX" --location="$REGION" --project="$PROJECT_ID" --quiet
fi
for name in database-url internal-token trainer-email trainer-password db-password gemini-key; do
  if gcloud secrets describe "$PREFIX-$name" --project="$PROJECT_ID" >/dev/null 2>&1; then
    gcloud secrets delete "$PREFIX-$name" --project="$PROJECT_ID" --quiet
  fi
done
for name in api ai node; do
  sa="$PREFIX-$name@$PROJECT_ID.iam.gserviceaccount.com"
  if gcloud iam service-accounts describe "$sa" --project="$PROJECT_ID" >/dev/null 2>&1; then
    if [[ "$name" == node ]]; then
      gcloud projects remove-iam-policy-binding "$PROJECT_ID" --member="serviceAccount:$sa" \
        --role=roles/container.defaultNodeServiceAccount --condition=None --quiet >/dev/null
    fi
    gcloud iam service-accounts delete "$sa" --project="$PROJECT_ID" --quiet
  fi
done
if gcloud compute networks subnets describe "$PREFIX" --region="$REGION" --project="$PROJECT_ID" >/dev/null 2>&1; then
  gcloud compute networks subnets delete "$PREFIX" --region="$REGION" --project="$PROJECT_ID" --quiet
fi
if gcloud compute networks describe "$PREFIX" --project="$PROJECT_ID" >/dev/null 2>&1; then
  gcloud compute networks delete "$PREFIX" --project="$PROJECT_ID" --quiet
fi
echo 'Inspect residual disks, addresses and billing below. Log storage and budget alerts are retained.'
gcloud compute disks list --project="$PROJECT_ID" --format='table(name,zone,sizeGb,users)'
gcloud compute addresses list --project="$PROJECT_ID" --format='table(name,region,address,status)'
mv .deployment-state/state.json .deployment-state/cleaned-state.json
echo 'Cleanup finished. Confirm no eduleem-demo compute remains in Console; billing reports may lag.'
