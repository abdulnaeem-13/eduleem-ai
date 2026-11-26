#!/usr/bin/env bash
# Read-only checks. Does not enable APIs or provision resources.
set -euo pipefail
PROJECT_ID="${1:?Usage: bash infra/cloud-shell-preflight.sh YOUR-PROJECT-ID}"
[[ "$PROJECT_ID" =~ ^[a-z][a-z0-9-]{4,61}[a-z0-9]$ ]] || { echo 'Invalid project ID'; exit 1; }
for command in gcloud docker kubectl python3; do command -v "$command" >/dev/null; done
echo 'Signed-in account:'
gcloud auth list --filter=status:ACTIVE --format='value(account)'
gcloud projects describe "$PROJECT_ID" --format='table(projectId,projectNumber,lifecycleState)'
echo 'Billing must show billingEnabled: true:'
gcloud billing projects describe "$PROJECT_ID" --format='yaml(billingEnabled,billingAccountName)'
docker info --format 'Docker engine: {{.ServerVersion}}'
echo 'Existing clusters (a disabled API can make this read-only check unavailable):'
gcloud container clusters list --project="$PROJECT_ID" --format='table(name,location,currentNodeCount)' --quiet || true
echo 'Check Console Billing: Free trial, remaining credit, and create a $20 project budget.'
echo 'In AI Studio, verify a separate Gemini key project says Free tier and select a free model.'
echo 'No cloud resources were created by this preflight.'
