# EduMate AI Architecture

## System overview

```mermaid
flowchart LR
  Student[Student] --> UI[Streamlit dashboard]
  UI -->|Bearer token / REST| API[FastAPI]
  API --> Auth[JWT authentication]
  API --> DB[(MySQL metadata, users, chats, quizzes)]
  API --> Files[PDF storage]
  API --> Graph[LangGraph tutor workflow]
  Graph --> Process[Document processing agent]
  Process --> Ingest[Document processing service]
  Ingest --> PyPDF[PyPDF extraction and page metadata]
  Ingest --> Split[LangChain text splitter]
  Split --> Embeddings[Hugging Face sentence-transformers]
  Embeddings --> Chroma[(Chroma vector database)]
  Graph --> Retrieve[Retrieval agent]
  Retrieve --> Chroma
  Graph --> Generate[Answer / summary / quiz agent]
  Generate --> Provider[Configurable LLM provider]
  Generate --> Evaluate[Grounding evaluation agent]
  API --> Docs[OpenAPI / Swagger UI]
```

## Repository layout

```text
edumate-ai/
├── app/
│   ├── api/routes/          # Auth, documents, tutoring, and learning endpoints
│   ├── agents/              # Shared-state LangGraph workflow
│   ├── core/                # Settings, security, and logging
│   ├── db/                  # SQLAlchemy engine, session, and models
│   ├── schemas/             # Request/response validation
│   ├── services/            # PDF, vector store, LLM, and learning services
│   └── main.py              # FastAPI application
├── frontend/                # Streamlit student dashboard
├── docs/                    # Submission, deployment, and interview materials
├── scripts/                 # Sample PDF and utility scripts
├── tests/                   # Focused automated tests
├── storage/                 # Runtime uploads and Chroma data (git-ignored)
├── .env.example
├── Dockerfile
├── render.yaml
└── requirements.txt
```

## Request flows

1. **Upload:** an authenticated request stores each PDF under a UUID and creates a SQL document record. The LangGraph document-processing agent extracts page-aware text, chunks it, embeds it, and persists vectors in a collection scoped to the student. Processing status and errors remain visible in the API.
2. **Ask:** the tutor graph retrieves relevant chunks from the student's selected documents, generates a context-grounded answer, checks its grounding, and persists the exchange with source/page citations.
3. **Study:** summary and quiz actions use the same retrieval/generation graph. Quiz attempts and scores are persisted; learning statistics are derived from SQL records.

## Runtime boundaries

- MySQL stores identities and structured learning activity. `DATABASE_URL` can point to MySQL; SQLite is the local-development default.
- Original PDFs and Chroma indexes live under `STORAGE_DIR`, never in the relational database.
- `LLM_PROVIDER` selects OpenAI, Gemini, or an OpenAI-compatible local/Llama endpoint. Provider credentials and URLs are environment configuration only.
- Hugging Face sentence-transformer embeddings are used independently of the generation provider.
- Render deployment needs a persistent disk for `STORAGE_DIR` and an externally managed MySQL database. The Streamlit process connects to the deployed API via `API_BASE_URL`.

## Operational and safety considerations

- Private endpoints require a signed bearer token; uploaded documents are isolated by user ID.
- API documentation is exposed by FastAPI at `/docs`.
- File size/type limits, bounded retrieval, request validation, and explicit processing failures avoid silently accepting unusable data.
- This project is an educational assistant, not a substitute for instructor-approved study materials. Retrieval-based answers cite their evidence and indicate when the supplied files do not contain an answer.
