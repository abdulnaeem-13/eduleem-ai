# Course retrieval and grounding on Google Cloud

1. Trainers upload text-based PDF, Markdown or text files up to 5 MB. PDF extraction retains page numbers. Chunks contain up to approximately 165 words including overlap, and each chunk receives a stable content-derived ID. Scanned PDFs require OCR before upload.
2. The local demo uses files and SQLite. In the GCP deployment, Cloud Storage keeps private original files and Cloud SQL PostgreSQL stores chunks with pgvector embeddings. The upload endpoint finishes indexing before it reports success.
3. Vertex AI generates 768-dimensional document vectors with RETRIEVAL_DOCUMENT and query vectors with RETRIEVAL_QUERY. Database queries restrict results to the student's enrolled course before cosine-distance ordering. The learning engine also matches titles, topic headings, normalized abbreviations and passage terms, with a relevance threshold that continues to reject unsupported requests.
4. Offline mode quotes retrieved course excerpts. With AI_PROVIDER=gcp, Gemini selects supporting evidence using structured JSON. The server validates every source ID and exact quote before rendering the answer with source titles and page numbers. Insufficient evidence produces an abstention. Trainers remain responsible for source accuracy.
5. Gemini can generate assessment questions with four choices and an exact supporting quote. Invalid source IDs, answer keys, options or quotes are rejected. The local fallback uses course-card matching questions and cloze questions from uploaded notes. The API keeps the answer key server-side and records one submission per quiz.
6. Topic scores below 65% produce support recommendations and scores of at least 80% indicate a strong topic. Study plans prioritize weak areas and use the selected target role. Interview feedback reports keyword coverage against course references.

Cloud SQL holds the shared catalog used by all AI replicas. Upload retries reuse the content-addressed Cloud Storage object and upsert the same chunk IDs. Original files can remain in the bucket after an indexing failure, and the trainer can retry. Changing the embedding model requires reindexing the full catalog.

Use Google Cloud Workload Identity for API authentication and Secret Manager for application/database credentials. See [the deployment guide](GCP.md) and [architecture](ARCHITECTURE.md).


Bundled course notes are merged with stored uploads in both local and GCP modes. This makes newly shipped notes available after restarting an upgraded installation even before a cloud vector reindex. The bootstrap Job can still refresh Cloud SQL's indexed starter vectors. Stored uploads are filtered by course and retained, while current bundled starter content replaces older starter records.

The downloadable course PDFs and backend/course_manifest.json are generated together. Each bundled concept's citation includes its actual PDF filename and start page. Every guide was checked for extractable text and the application's size, page-count and chunk limits.
