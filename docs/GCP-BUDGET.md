# Low-credit GCP demonstration

This is the recommended profile for the current US$20 short-demonstration budget. Preparing these files does not deploy anything. The scripts have not yet been exercised against a live GCP project. They require your authenticated Cloud Shell session, an active trial billing account and sufficient GKE quota.

## Services and tradeoffs

| Purpose | Budget deployment |
|---|---|
| Generative AI | Gemini Developer API using a separately verified AI Studio Free-tier key/project |
| Retrieval | PostgreSQL pgvector on the GKE node, deterministic local lexical vectors, existing relevance checks and citations |
| Application database | PostgreSQL on a 10 GiB standard persistent disk on GKE |
| Containers | Three independent frontend/API/AI Deployments; PostgreSQL is a fourth Deployment |
| Kubernetes | One zonal GKE Standard cluster, one e2-standard-2 node, no node autoscaler |
| Images | Artifact Registry, three images |
| Original learning files | Private Cloud Storage bucket |
| Credentials | Secret Manager, Workload Identity, no downloaded service-account keys |
| Monitoring | Cloud Logging for system/workload logs; basic system metrics in Cloud Monitoring |
| Browser access | Cloud Shell HTTPS Web preview and Kubernetes port forwarding |

The full managed-service alternative remains in GCP.md. Do not run both profiles. This budget profile creates no Cloud SQL instance, Vertex AI endpoint, public application load balancer, GPU or paid embedding calls. It retains Kubernetes for your project evaluation. Cloud Run would usually be cheaper for an idle web app, but would not demonstrate Kubernetes pod scaling and recovery.

Local vectors are lexical features, not semantic model embeddings. Course isolation, relevance validation and source references still apply. Gemini selects verified supporting quotes and generates assessments through the existing grounding validation; it does not fine-tune a model. Unrelated or unsupported questions still receive an abstention. All replicas share PostgreSQL, so uploads and accounts survive an application pod replacement.

This is a demonstration design: one node is a single point of failure, PostgreSQL is self-managed without automated backups or high availability, and the demo application database user owns its database. The private database Service and NetworkPolicy restrict in-cluster access. Workload identity grants each application access only to the secrets it needs. The database password is also copied to a namespace-scoped Kubernetes Secret for PostgreSQL startup. Export needed data before cleanup.

## Cost plan

Use **8 hours or less** for the first deployment and demonstration, then run cleanup. US$20 is your planning ceiling, not an enforced billing cap. Do not leave this cluster running for the whole 90-day trial.

The published us-central1 e2-standard-2 on-demand compute price checked on 19 November 2026 was approximately US$0.067/hour: about US$0.54 for 8 hours, before storage, external node IPv4, logging, networking and image storage. A rough planning allowance is US$2–5 for a short, light-use day, assuming no other project resources; this is an estimate, not a quote or guarantee. Actual region pricing, taxes and billing-account free-tier sharing can change the total. GKE has an eligible monthly cluster-management credit; that does not make worker nodes free.

Six active Secret Manager versions are used with Gemini enabled (five without). These can fit the published six-version free tier if that allowance is not already used elsewhere on the billing account. Images, logs and uploads must also remain small. The bucket disables soft deletion for this disposable demo, so deleting it really removes its files; do not use this policy for important data.

Before provisioning, create a project-filtered **US$20 budget** in Billing > Budgets, with alerts at 25%, 50%, 75% and 90%. Exclude promotional-credit adjustments if the budget editor offers that setting, so credit-covered usage is still counted. Budget alerts may be delayed and never stop spending automatically. Keep your account on Free trial; this workflow does not upgrade it. Check Billing Reports and the trial-credit panel during the demo.

## 1. Confirm the Gemini Free tier first

The current trial rules exclude Vertex AI/Gemini platform usage for accounts joining or upgrading on/after 16 November 2026. Trial credit also cannot pay for Gemini API in AI Studio. Its **Free tier is separate**.

1. Open https://aistudio.google.com/apikey and sign in.
2. Use a project showing **Free tier**. Prefer a separate project with no paid billing enabled for this API key. Your GKE deployment project can remain linked to trial billing.
3. Complete project/account verification if Google requests it. Region, account and model eligibility and request limits apply. If Free tier is unavailable, keep the offline tutor; do not upgrade billing to bypass it for this demonstration.
4. Select an available text model explicitly listed as free in your project's model/pricing view. Copy its exact model ID. Do not assume that every Gemini model is free.
5. Create a restricted Gemini API key. Keep it private. Do not put it in source files, a terminal command, a Git repository or chat.

The deployment script asks for a Free-tier confirmation, model ID and a hidden key. It verifies a small JSON request **before** provisioning infrastructure and then stores the key in Secret Manager. That request verifies API access, not the billing tier: the SDK cannot guarantee your account is free. It never enables paid Gemini billing, switches to another model or retries failed requests automatically. If you later change the key project's billing tier, calls may become billable; revoke the key if you no longer need it. Free-tier data handling differs from paid service; upload only appropriate demonstration material.

## 2. Open Cloud Shell and upload the project

1. In Google Cloud Console, select your intended deployment project. Copy its **project ID**, not the display name or project number.
2. Click **Activate Cloud Shell** (the terminal icon near the top right). Complete Google's sign-in/authorization prompt.
3. In the Cloud Shell terminal menu, choose **Upload**, and upload Eduleem-AI-GCP.zip supplied with this update.
4. Run these commands in **Cloud Shell**, not Windows PowerShell. Change the placeholder to your real project ID:

```bash
unzip -q Eduleem-AI-GCP.zip -d eduleem-upload
cd eduleem-upload/eduleem-ai
bash -n infra/cloud-shell-deploy.sh
bash -n infra/cloud-shell-cleanup.sh
bash infra/cloud-shell-preflight.sh YOUR-PROJECT-ID
```

Use a new extraction directory if eduleem-upload already exists; keep an existing deployment's `.deployment-state/state.json`. It contains resource names and creation time, not passwords. Preflight checks credentials, project/billing and local tools without provisioning. If quota is insufficient, stop and inspect it; never create extra nodes or a second cluster as a workaround. The plan uses one 2-vCPU node in us-central1-a.

## 3. Create the demonstration

After confirming the trial, budget and AI Studio tier:

```bash
bash infra/cloud-shell-deploy.sh YOUR-PROJECT-ID --create
```

The script explains its prompts. It builds three images using Cloud Shell's Docker engine, pushes them to Artifact Registry, creates isolated resources, a one-node zonal GKE cluster, private storage, service identities and secrets, then applies the manifests and indexes the bundled curriculum. Initial provisioning may take 10–25 minutes. Do not rerun a partially failed deployment blindly: it intentionally refuses to create a second resource set. Keep the error and use the state file to inspect/clean the first attempt. A failed build can leave its registry behind; a failed cluster deployment can leave billable compute behind.

If the script says the namespace or secret already exists, check that you are using the intended cluster. The workflow never adopts existing eduleem-demo resources. This script is a first-deployment workflow, not a rolling-update or migration tool.

## 4. Open the app and demonstrate it

```bash
kubectl -n eduleem port-forward --address=0.0.0.0 service/frontend 8080:8080
```

Keep that terminal running. In Cloud Shell click **Web preview > Preview on port 8080**. This opens an authenticated HTTPS preview; it is not a permanent public URL. Register a student, or sign in with the trainer credentials you entered. Demo login buttons are disabled in this profile.

From a second Cloud Shell terminal, in the project directory:

```bash
kubectl -n eduleem get pods
kubectl -n eduleem logs deployment/ai --tail=30
kubectl -n eduleem scale deployment/ai --replicas=3
kubectl -n eduleem rollout status deployment/ai --timeout=5m
kubectl -n eduleem get pods -l app=ai
kubectl -n eduleem rollout restart deployment/ai
kubectl -n eduleem rollout status deployment/ai --timeout=5m
kubectl -n eduleem scale deployment/ai --replicas=1
```

Ask the tutor course questions, upload a guide as trainer, generate and submit a 10-question quiz, and check skill gaps and trainer progress. Take screenshots of the running pods, answers with references and assessment results. The scripts do not manufacture deployment evidence. Scaling AI pods does not increase node count, but concurrent Gemini calls share the same free project quota. A quota error returns a temporary-provider error rather than switching to a paid endpoint.

If Pods are Pending, inspect `kubectl -n eduleem describe pod POD-NAME`; do not increase node count automatically. If API/AI Pods initially restart while PostgreSQL and IAM bindings become ready, inspect the rollout and bootstrap Job. For an image-pull error verify the node service account's repository reader grant. For Secret Manager 403s verify workload identity bindings and allow IAM propagation. A generated PDF upload is limited to 5 MiB and must contain selectable text.

## 5. Stop credit consumption after the demo

Closing the browser, closing Cloud Shell or pressing Ctrl+C on port-forward **does not stop the cloud resources**. Export any needed database data/materials, then from the same project directory run:

```bash
bash infra/cloud-shell-cleanup.sh --delete-demo-data
```

This intentionally deletes the namespace, database disk, cluster, bucket with uploads, image repository, secrets, dedicated service accounts and network recorded for this demo. It refuses guessed resource targets and does not delete your GCP project, other clusters or your Gemini key's separate AI Studio project. Revoke that Gemini key separately when finished. Logs/budget alerts can remain, and billing reports may lag. Check Compute Engine > Disks, VM instances and IP addresses, GKE > Clusters and Billing Reports to confirm no unexpected resources remain. If cleanup errors, inspect the error and continue cleanup; do not assume costs have stopped.

## References

- Trial terms: https://docs.cloud.google.com/free/docs/free-cloud-features
- Gemini free/paid prices: https://aistudio.google.com/docs/pricing
- Gemini keys and project verification: https://aistudio.google.com/docs/api-key
- GKE pricing: https://cloud.google.com/kubernetes-engine/pricing
- E2 compute pricing: https://cloud.google.com/compute/all-pricing
- Secret Manager pricing: https://cloud.google.com/secret-manager/pricing
