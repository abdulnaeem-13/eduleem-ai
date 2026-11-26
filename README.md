# Eduleem AI — Google Cloud edition

A course-grounded learning and career workspace for seven Eduleem training programs. The zero-cost edition runs on your computer with React, two FastAPI services, and SQLite. The built frontend is included in the downloadable package.

For the **US$20 short GCP demonstration**, start with [the low-credit Cloud Shell guide](docs/GCP-BUDGET.md). It uses one GKE node, PostgreSQL/pgvector on that node, private Cloud Storage, Secret Manager, Artifact Registry and basic monitoring. Gemini Developer API is optional and requires a separately confirmed AI Studio Free-tier project/key. No cloud resources have been created by preparing this package. The older fully managed GCP profile costs more and is not the recommended trial path.

Your selected project IDs and copy-ready Cloud Shell commands are in [START-GCP-DEPLOYMENT.md](START-GCP-DEPLOYMENT.md).

## Run on Windows

Extract the project and double-click **Start Eduleem.cmd**, or run these commands from the project directory with Python 3.11 or newer:

```powershell
python -m pip install -r backend/requirements.txt
python run.py
```

Open **http://127.0.0.1:8000**. Choose **Student demo** or **Trainer demo** on the sign-in page, or create a student account. The sample student starts with three example assessment results. Changes persist in the `data/` directory. Press **Ctrl+C** to stop. Use `python run.py --data-dir data/clean-demo` to start an independent demo dataset. To use a different port, pass `--port` and `--ai-port`.

The first setup downloads free dependencies. After setup, the default tutor and quizzes work offline with included starter notes and uploaded material. No API key or cloud account is needed for the local demo. The default mode extracts cited answers and uses course-based quiz templates. For a local generative model, install [Ollama](https://ollama.com/), run `ollama pull qwen2.5:3b` and make sure its service is running, then start the app:

```powershell
$env:AI_PROVIDER='ollama'
$env:OLLAMA_MODEL='qwen2.5:3b'
python run.py
```

The optional model runs on your own hardware; a model download and sufficient RAM are required. Vertex AI configuration is documented in the GCP deployment guide.

## Updated tutor and course guides

The tutor includes 234 concepts across all seven courses. It recognizes topic headings and common abbreviations such as AI, ML, RAG, GKE and MFA. Course citations point to the PDFs and their verified page numbers in **course_materials/**.

To update an existing local installation, stop the app, copy the updated **backend/** and **course_materials/** folders into the existing project, and start it again. Keep the existing **data/** directory to retain accounts and scores. The new bundled content is loaded at startup and does not require trainer upload.

Optional trainer uploads are described in [the course PDF instructions](course_materials/README.md). These guides cover common fundamentals rather than every possible question. Add specialist course material as needed.

## Walk through the demo

1. **Student:** Create an account, select Google Cloud Administrator, or open the seeded student. Ask “Explain Google Cloud VPC networks.” Open a citation. Ask “How do I bake a banana cake?” to see the tutor decline.
2. **Assessment:** Generate ten GCP Networking questions and submit answers. Open the review, including the source behind each explanation. Open **Skill Gaps** and generate a study plan. A topic falls into “needs support” below 65%.
3. **Career:** Set a target role, generate an interview prompt, submit a practice response, then build a roadmap. The feedback measures concepts mentioned and shows a course reference.
4. **Trainer:** Sign in with **Trainer demo** and review the student's progress and study plan. Upload a text-based PDF or text file from **Course Library**, then switch back to the student and ask about something unique from the upload.

The [recorded walkthrough](docs/eduleem-demo.webm) and screenshots show the local app. The starter notes are compact sample teaching material; trainers can add their actual course files. The catalog includes Google Cloud Administrator, AWS Solutions Architect, DevOps, Google Cloud, Artificial Intelligence, Data Science, and Cybersecurity.

## Develop and test

To rebuild the UI, install Node.js 22 and run `npm ci` followed by `npm run build` inside `frontend/`. Then rerun `python run.py` from the root. `python tests/smoke.py` exercises the HTTP API against a running **offline demo**, including PDF ingestion and access checks. It creates a synthetic user and adds a small synthetic PDF.

The three Dockerfiles build independently from the repository root. With a Docker-compatible runtime and Docker Compose:

```powershell
docker compose up --build -d
```

Open **http://127.0.0.1:8080**. For the zero-spend Kubernetes route, install Docker, kind and kubectl, then run `./infra/kind-demo.ps1`. Keep **kubectl --context kind-eduleem -n eduleem port-forward svc/frontend 8080:8080** running in a second terminal. Capture the one-to-three replica and pod replacement test with:

```powershell
./infra/kind-demo.ps1 -Evidence | Tee-Object kind-evidence.txt
```

Install the Python dependencies before running that test. On a shared machine or with real data, disable demo accounts, set a strong internal token, use TLS and narrow trainer access as appropriate. Use `python run.py --no-demo` to disable demo account creation; use a fresh data directory so previous demo accounts are absent. Set `TRAINER_EMAIL` and `TRAINER_PASSWORD` securely before initial startup to create a trainer in that directory.

## Deploy to Google Cloud

Follow [the GCP deployment guide](docs/GCP.md). It includes GKE, Artifact Registry image builds, Cloud SQL PostgreSQL and pgvector, Vertex AI Gemini chat and embeddings, Cloud Storage uploads, Secret Manager credentials, Workload Identity, public HTTPS, and scaling/restart commands.

GCP uses identity-based Google API authentication. Set AI_PROVIDER=gcp, SEARCH_PROVIDER=gcp and the settings described in the guide. The GKE manifests fetch database and application credentials from Secret Manager. Uploaded material is indexed synchronously before success is returned. All AI replicas query the shared Cloud SQL vector catalog.

Google Cloud usage can incur charges. Verify GCP billing, trial eligibility, model access and quota before provisioning.

Run the provider checks after installing backend/requirements-gcp.txt with **python -m unittest discover -s tests -p test_gcp.py**. The HTTP smoke test still targets the offline demo.

## Project links

- [Google Cloud architecture and security design](docs/GCP-ARCHITECTURE.md)
- [Ingestion, retrieval and assessment design](docs/RAG.md)
- [Google Cloud setup, Artifact Registry, GKE and monitoring runbook](docs/GCP.md)
- [Verification and deliverable status](docs/VERIFICATION.md)

The source is ready to import into a private GitHub repository. From a clean extracted project, use GitHub Desktop's **Add Local Repository** and **Publish repository**, or initialize Git and push to a new empty repository you own. The ignore file excludes local data, credentials, build artifacts and generated GCP configuration.

