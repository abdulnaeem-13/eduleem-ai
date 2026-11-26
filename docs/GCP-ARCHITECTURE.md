# Google Cloud architecture

## Recommended short-demonstration profile

```mermaid
flowchart LR
    U[Student or trainer] --> W[Cloud Shell HTTPS preview]
    W --> F[Frontend]
    subgraph GKE[One zonal GKE node]
      F --> A[FastAPI API]
      A --> I[AI service - 1 to 3 pods]
      A --> D[(PostgreSQL + pgvector on persistent disk)]
      I --> D
      J[Bootstrap Job - local lexical vectors] --> D
    end
    I --> G[Gemini Developer API - separately verified Free tier]
    I --> B[Private Cloud Storage]
    S[Secret Manager via Workload Identity] --> A
    S --> I
    R[Artifact Registry] -. Images .-> GKE
    GKE -. Basic logs and system metrics .-> M[Cloud Logging and Monitoring]
```

See [GCP-BUDGET.md](GCP-BUDGET.md). This profile has no Cloud SQL proxy, public application load balancer or Vertex AI calls. It uses local lexical vectors rather than paid semantic embeddings. PostgreSQL's persistent disk survives pod replacement; a single node and database are demonstration limitations. Gemini availability and Free-tier status must be verified in AI Studio before deployment. Preparation and tests are not evidence of a live deployment.

## Optional fully managed profile

```mermaid
flowchart LR
    U[Student or trainer] -->|HTTPS| L[GKE Ingress and managed certificate]
    subgraph GKE[Google Kubernetes Engine]
      L --> F[React and Nginx]
      F --> A[FastAPI API]
      A -->|Internal token| I[FastAPI learning engine]
      A --> P1[Cloud SQL Auth Proxy]
      I --> P2[Cloud SQL Auth Proxy]
      J[Bootstrap Job] --> P3[Cloud SQL Auth Proxy]
    end
    P1 --> D[(Cloud SQL PostgreSQL)]
    P2 --> D
    P3 --> D
    I -->|Gemini chat and embeddings| V[Vertex AI]
    J -->|Starter document embeddings| V
    I -->|Original uploads| B[(Cloud Storage)]
    S[Secret Manager] -->|Workload Identity| A
    S -->|Workload Identity| I
    S -->|Workload Identity| J
    R[Artifact Registry] -. Images .-> GKE
    GKE -. Logs and metrics .-> M[Cloud Logging and Monitoring]
```

Cloud SQL stores accounts, session hashes, assessments, and course chunks with 768-dimensional pgvector embeddings. Vector search filters by the signed-in student's course before ranking. Gemini receives retrieved excerpts, and the server validates source IDs and exact quotes before displaying tutor evidence. The current conservative keyword relevance check still applies after vector retrieval.

Cloud Storage keeps original PDF, Markdown and text uploads in a private bucket. Uploads index synchronously before success. Content-derived IDs allow retrying an upload without duplicate chunk records. An indexed original can remain in storage when embedding or indexing fails, and a trainer can retry the upload. The bootstrap Job seeds the sample catalog.

Each API/AI Pod uses a distinct Kubernetes service account bound to a Google service account through Workload Identity. Secret Manager access is granted at individual secret scope. Cloud SQL Auth Proxy runs as a native sidecar and encrypts the external database connection. The demo shares one application database role between the API and learning service. Separate database roles can be provisioned for stricter production isolation.

The public configuration creates an HTTPS load balancer with a managed certificate when a domain is supplied. Otherwise the frontend remains ClusterIP for a local port-forward. Session cookies are HttpOnly, SameSite Strict and Secure in the GCP deployment. Demo accounts are disabled, and trainer credentials come from Secret Manager.

All uploaded chunks and user records live outside GKE, so scaling AI replicas does not require sharing SQLite files or writable volumes. The bundled local SQLite mode and optional Ollama model remain available for running the demo on your computer.
