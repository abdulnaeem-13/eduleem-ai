# Deploy Eduleem AI on Google Cloud

**For the current US$20 short demonstration, use [GCP-BUDGET.md](GCP-BUDGET.md) instead.** The commands below are the optional, more expensive managed-service profile. Do not run both. Current trial rules exclude Vertex AI/Gemini platform services for accounts joining or upgrading on/after 16 November 2026; do not assume trial credit covers this profile's AI calls. Gemini API Free tier is a separate alternative implemented by the budget profile. Check current terms and model access before creating resources.

The primary cloud deployment now uses GKE, Artifact Registry, Vertex AI, Cloud SQL PostgreSQL with pgvector, Cloud Storage, Secret Manager, and Cloud Logging/Monitoring. The local SQLite demo still runs with Start Eduleem.cmd and needs no cloud credentials.

## Costs and prerequisites

GKE worker compute, Cloud SQL, Vertex AI, Artifact Registry storage, Cloud Storage, and public load balancing can incur charges. GKE's free-tier cluster credit covers eligible cluster management fees only. Confirm your Google Cloud billing/trial credit, permissions, model access and regional quota before provisioning. Budget alerts notify you and do not automatically stop resources.

Official references:
- https://cloud.google.com/kubernetes-engine/pricing
- https://cloud.google.com/free/docs/free-cloud-features
- https://cloud.google.com/sql/docs/postgres/connect-kubernetes-engine
- https://cloud.google.com/sql/docs/postgres/extensions
- https://cloud.google.com/vertex-ai/generative-ai/docs/embeddings/get-text-embeddings

Install Python 3.11+, Docker, gcloud CLI, kubectl, and the GKE auth plugin. Run commands from the extracted eduleem-ai folder in a PowerShell terminal. Start Docker before building images. The commands below create billable Google Cloud resources. No resources were provisioned when this package was prepared.

## 1. Select your project

Create or select a project in the Google Cloud Console and attach the intended billing account. Copy the actual project ID. Choose a region available for your models, Cloud SQL and GKE.

```powershell
gcloud auth login
$project = 'YOUR-PROJECT-ID'
$region = 'us-central1'
$zone = 'us-central1-a'
gcloud config set project $project
gcloud services enable container.googleapis.com artifactregistry.googleapis.com aiplatform.googleapis.com sqladmin.googleapis.com storage.googleapis.com secretmanager.googleapis.com compute.googleapis.com
gcloud components install kubectl gke-gcloud-auth-plugin
```

In Vertex AI, select an available Gemini chat model with structured JSON output and the gemini-embedding-001 embedding model. This integration requests 768-dimensional document/query embeddings. Model IDs and regional availability change, so use a chat model currently offered in your project.

## 2. Create storage and PostgreSQL

```powershell
$bucket = "$project-eduleem-materials"
gcloud storage buckets create "gs://$bucket" --location=$region --uniform-bucket-level-access --public-access-prevention
gcloud sql instances create eduleem-db --database-version=POSTGRES_16 --edition=ENTERPRISE --tier=db-f1-micro --region=$region --storage-size=10 --storage-auto-increase
gcloud sql databases create eduleem --instance=eduleem-db
$sqlInstance = gcloud sql instances describe eduleem-db --format='value(connectionName)'
```

The shared-core tier is suitable for a small demo. If the tier is unavailable, inspect supported tiers and their price before selecting a replacement. The instance needs a public IP for the supplied Auth Proxy configuration. The proxy secures the Cloud SQL connection using IAM and TLS without public authorized-network rules.

In Cloud SQL Console, set the administrative password, then create a built-in database user named eduleem with a strong password. Open Cloud SQL Studio as the administrative user and select the **eduleem** database. Execute:

```sql
CREATE EXTENSION IF NOT EXISTS vector;
GRANT CONNECT ON DATABASE eduleem TO eduleem;
GRANT USAGE, CREATE ON SCHEMA public TO eduleem;
```

Application startup and the bootstrap Job create the tables using the eduleem database user. Vector extension installation is an administrative operation done once, before bootstrap.

## 3. Create secrets and identities

Create four secrets in Secret Manager Console. Enter the values in the Console rather than shell history.

| Secret ID | Value |
|---|---|
| eduleem-database-url | postgresql://eduleem:URL_ENCODED_PASSWORD@127.0.0.1:5432/eduleem?sslmode=disable |
| eduleem-internal-token | A strong random token, shared by API and AI |
| eduleem-trainer-email | Your initial trainer email |
| eduleem-trainer-password | A strong password of at least 10 characters |

URL-encode reserved characters in the database password. The local connection uses the same Pod's Cloud SQL Auth Proxy, which handles the encrypted network connection to Google Cloud. No Google API key or downloaded service-account JSON key is needed.

```powershell
foreach ($app in 'api','ai') {
    gcloud iam service-accounts create "eduleem-$app"
    $account = "eduleem-$app@$project.iam.gserviceaccount.com"
    gcloud projects add-iam-policy-binding $project --member="serviceAccount:$account" --role=roles/cloudsql.client
    foreach ($secret in 'eduleem-database-url','eduleem-internal-token') {
        gcloud secrets add-iam-policy-binding $secret --member="serviceAccount:$account" --role=roles/secretmanager.secretAccessor
    }
    gcloud iam service-accounts add-iam-policy-binding $account --role=roles/iam.workloadIdentityUser --member="serviceAccount:$project.svc.id.goog[eduleem/$app]"
}
$apiAccount = "eduleem-api@$project.iam.gserviceaccount.com"
foreach ($secret in 'eduleem-trainer-email','eduleem-trainer-password') {
    gcloud secrets add-iam-policy-binding $secret --member="serviceAccount:$apiAccount" --role=roles/secretmanager.secretAccessor
}
$aiAccount = "eduleem-ai@$project.iam.gserviceaccount.com"
gcloud projects add-iam-policy-binding $project --member="serviceAccount:$aiAccount" --role=roles/aiplatform.user
gcloud storage buckets add-iam-policy-binding "gs://$bucket" --member="serviceAccount:$aiAccount" --role=roles/storage.objectUser
```

Pods use Workload Identity. Secrets are fetched on process startup. Rotate a secret by adding a version and then restarting the affected deployment. The initial trainer password seeds a new account only, so reset the account password separately if it already exists.

## 4. Create Artifact Registry and GKE

```powershell
gcloud artifacts repositories create eduleem --repository-format=docker --location=$region
gcloud container clusters create eduleem --zone=$zone --num-nodes=1 --machine-type=e2-standard-2 --disk-size=30 --workload-pool="$project.svc.id.goog" --workload-metadata=GKE_METADATA --enable-dataplane-v2 --enable-ip-alias
gcloud container clusters get-credentials eduleem --zone=$zone
```

Use a supported GKE version with native sidecar support (1.29 or newer). The manifests use native Cloud SQL proxy sidecars so the bootstrap Job can exit cleanly. The worker service account must be able to pull Artifact Registry images. Resolve its email and grant repository-scoped reader access if it does not already have access:

```powershell
$nodeAccount = gcloud container clusters describe eduleem --zone=$zone --format='value(nodeConfig.serviceAccount)'
if ($nodeAccount -eq 'default') {
    $projectNumber = gcloud projects describe $project --format='value(projectNumber)'
    $nodeAccount = "$projectNumber-compute@developer.gserviceaccount.com"
}
gcloud artifacts repositories add-iam-policy-binding eduleem --location=$region --member="serviceAccount:$nodeAccount" --role=roles/artifactregistry.reader
```

## 5. Build and push the three images

```powershell
$tag = 'gcp-v1'
$registry = "$region-docker.pkg.dev/$project/eduleem"
gcloud auth configure-docker "$region-docker.pkg.dev"
docker build -f frontend/Dockerfile -t "$registry/eduleem-frontend:$tag" .
docker build -f backend/Dockerfile.api -t "$registry/eduleem-api:$tag" .
docker build -f backend/Dockerfile.ai -t "$registry/eduleem-ai:$tag" .
foreach ($app in 'frontend','api','ai') { docker push "$registry/eduleem-${app}:$tag" }
```

## 6. Render manifests and bootstrap course vectors

Set your chat model to an actual model ID available in the selected region. Choose a new tag when changing an image.

```powershell
$chatModel = 'YOUR-AVAILABLE-GEMINI-MODEL-ID'
python infra/render-gcp.py --project $project --region $region --tag $tag --sql-instance $sqlInstance --bucket $bucket --chat-model $chatModel
kubectl apply -f infra/.generated/gcp/app.yaml
kubectl apply -f infra/.generated/gcp/bootstrap.yaml
kubectl -n eduleem wait --for=condition=complete "job/eduleem-bootstrap-$tag" --timeout=1800s
kubectl -n eduleem logs "job/eduleem-bootstrap-$tag" -c ai
foreach ($app in 'api','ai','frontend') { kubectl -n eduleem rollout status "deployment/$app" --timeout=300s }
```

The Job installs application tables and indexes the bundled course notes using Vertex embeddings. It is safe to retry the same notes because chunk IDs and inserts are idempotent. Model calls on a retry can still consume quota and incur charges. Change embedding models only with a complete reindex to avoid mixing incompatible embeddings.

The AI service stores uploaded originals in Cloud Storage and indexes page-aware chunks in Cloud SQL before reporting success. Uploaded chunks are searchable by all AI replicas. An upload retry reuses its content-addressed object and upserts the same chunk IDs.

## 7. Use the app

For a private demo, keep this command running:

```powershell
kubectl -n eduleem port-forward svc/frontend 8080:8080
```

Open **http://localhost:8080** using the literal localhost hostname. The GCP manifest sets Secure cookies for HTTPS. Modern browsers support this local testing exception for localhost. Sign in with the trainer credentials stored in Secret Manager, upload a PDF, then create a student account to test course retrieval and assessment grading.

For a public HTTPS URL, rerun the renderer with **--hostname learn.YOUR-DOMAIN** and apply app.yaml again. This creates a GKE Ingress, BackendConfig and Google-managed certificate. Read its address with **kubectl -n eduleem get ingress eduleem-web**. Add a DNS A record for the hostname pointing to that address. Wait for **kubectl -n eduleem describe managedcertificate eduleem-web** to report Active before using HTTPS. Domain registration and load balancing can add costs. The configuration uses GKE's built-in Ingress controller. Sign in using your trainer credentials and register students. Demo accounts are disabled.

## 8. Scale, restart, and inspect logs

```powershell
kubectl -n eduleem scale deployment/ai --replicas=3
kubectl -n eduleem rollout status deployment/ai --timeout=300s
kubectl -n eduleem get pods -l app=ai
# Run a tutor query and assessment while all three replicas are ready.
$pod = kubectl -n eduleem get pods -l app=ai -o 'jsonpath={.items[0].metadata.name}'
kubectl -n eduleem delete pod $pod
kubectl -n eduleem rollout status deployment/ai --timeout=300s
kubectl -n eduleem logs deployment/api -c api --tail=50
kubectl -n eduleem logs deployment/ai -c ai --tail=50
```

GKE forwards container stdout/stderr to Cloud Logging when cluster logging is enabled. Use Logs Explorer with **resource.type="k8s_container" resource.labels.namespace_name="eduleem"**. Use GKE Workloads and Cloud Monitoring to inspect replicas, restarts and resource use. Save screenshots and before/after Pod lists for evaluation.

After saving your evidence, remove only resources dedicated to this demo. Deleting a GKE cluster leaves Cloud SQL, buckets, image repositories and other separately created resources. Check those resources and delete them individually, or delete an isolated project after confirming it contains only your demo.

## Verification limits

The local workflow and GCP adapter tests are provided. Live Vertex calls, GCS writes, Cloud SQL connectivity, image builds and GKE rollout require your own Google Cloud project and billing/quota. No Google Cloud resources, public app URL or live scaling evidence were created during this migration.
