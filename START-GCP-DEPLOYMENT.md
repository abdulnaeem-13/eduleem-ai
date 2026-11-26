# Your GCP demonstration

Your selected projects:

- GKE, storage and trial credit: **project-79c692f1-cf4d-4861-86c**
- Gemini Developer API key, reported Free tier: **gen-lang-client-0840342533**
- Budget: **up to US$20 of trial credit**, short demonstration, then cleanup.

Keep the Gemini project on Free tier. The deployment uses the key you enter, so it can authenticate to the separate Gemini project even though GKE runs in the trial-billed project. The script does not link or upgrade Gemini billing.

These are your supplied IDs; access, billing linkage, regional quota and Gemini availability have not yet been verified live. Your Windows laptop does not currently have gcloud available or a working Docker engine. Use **Google Cloud Shell** for these steps; it provides the required tools and asks you to authorize your own Google account.

1. Read [the budget guide](docs/GCP-BUDGET.md), including the cost estimate and cleanup instructions. Create a **US$20 project budget** with alerts in Cloud Billing. This is an alert, not a spending cap.
2. Open Google Cloud Console, select **project-79c692f1-cf4d-4861-86c**, and click **Activate Cloud Shell**.
3. Upload the updated **Eduleem-AI-GCP.zip** using the Cloud Shell terminal menu. Then run:

```bash
unzip -q Eduleem-AI-GCP.zip -d eduleem-upload
cd eduleem-upload/eduleem-ai
bash -n infra/cloud-shell-deploy.sh
bash -n infra/cloud-shell-cleanup.sh
bash infra/cloud-shell-preflight.sh project-79c692f1-cf4d-4861-86c
```

If eduleem-upload already exists, choose a new directory rather than overwriting a previous deployment's state. Preflight should show the expected account/project, `billingEnabled: true`, and a working Docker engine. If it fails, keep its error and stop before provisioning. Share error text without tokens or keys.

4. Once preflight succeeds and your AI Studio project still shows Free tier, run:

```bash
bash infra/cloud-shell-deploy.sh project-79c692f1-cf4d-4861-86c --create
```

When prompted, enter **TRIAL-20**, then **FREE**, then the exact model ID that AI Studio currently offers on Free tier. Enter trainer email/password and the Gemini key at their prompts. Password and key entry is hidden. Do not paste the key into chat. The script tests Gemini before creating infrastructure. It creates one GKE node and no Cloud SQL instance or application load balancer.

5. When the script reports that deployment is ready:

```bash
kubectl -n eduleem port-forward --address=0.0.0.0 service/frontend 8080:8080
```

Open **Cloud Shell > Web preview > Preview on port 8080**. Keep the terminal running. This is an authenticated demonstration URL. It is not a permanent publicly accessible application URL. The detailed guide includes the one-to-three-pod scaling and restart demonstrations.

6. Finish the first demonstration within **8 hours**, export anything you need, and delete its resources:

```bash
bash infra/cloud-shell-cleanup.sh --delete-demo-data
```

Closing Cloud Shell does not stop the cluster. Cleanup deletes demonstration accounts, assessment results, uploaded files, database disk, cluster, images and dedicated cloud identities. Check Console afterward for any residual disks/VMs/IPs; billing reports can be delayed. Revoke your separate Gemini API key when finished.

Status at packaging: code and manifests prepared; 19 regression tests passed; extracted package imports, local readiness and a cited AI-course answer passed. Live GCP deployment, Docker image builds, Gemini calls and cloud scaling/recovery remain unverified. The local background HTTP smoke rerun timed out in the Windows execution environment; the earlier release's local HTTP checks remain historical evidence only. No cloud resources or charges were created by this preparation.
