# EduMate AI — Project Submission Report

## Project abstract

EduMate AI is an educational assistant that turns a student's PDF study material into an interactive learning resource. It extracts page-aware text, creates overlapping chunks, embeds those chunks with a Hugging Face sentence-transformer, and saves vectors in a Chroma collection scoped to the student. A LangGraph workflow retrieves relevant evidence, generates a response through a configurable language model, and checks whether the response is supported. It also provides summaries, multiple-choice quizzes, exam notes, flashcards, general explanations, and a student progress dashboard. FastAPI exposes authenticated services, SQLAlchemy stores structured learning data in MySQL (or SQLite for local development), and Streamlit provides the user interface. PDFs and vector indexes are stored outside the relational database.

## Problem statement

Students often rely on scattered lecture PDFs, manual note-making, and generic chatbots that do not reliably ground answers in the class material. Finding relevant pages, producing practice questions, and tracking revision progress takes time. The project addresses these problems with a searchable, cited, student-specific study workflow.

## Objectives

1. Process multiple educational PDFs and preserve file/page metadata.
2. Answer questions using retrieved document context and citations.
3. Communicate when relevant evidence is not available instead of presenting unsupported document claims.
4. Generate summaries, exam notes, quizzes, and revision flashcards.
5. Provide general explanations at beginner, intermediate, or advanced level, including Telugu/English output requests.
6. Protect user data through authentication and per-user resource ownership.
7. Track uploads, questions, quiz performance, and revision progress.
8. Keep model providers and deployment settings configurable without source-code secrets.

## Scope

**Included:** PDF upload/list/preview/delete, text PDF extraction, optional OCR integration, vector indexing/retrieval, document Q&A with citations, conversation history, summaries, notes, quizzes and scoring, flashcards and revision status, general tutor, dashboard, REST API, authentication, MySQL-compatible data models, local SQLite mode, configuration templates, deployment guide, and submission/interview materials.

**Not included:** institution-wide LMS integration, automatic grading of long essays, guaranteed correctness of generated study content, production-scale multi-tenant operations, or a verified public deployment. Ingestion uses synchronous processing in the API process; a queue/worker is a future scale improvement.

## Existing and proposed systems

| Existing workflow | Proposed EduMate workflow |
|---|---|
| Manually search long PDF files | Retrieve semantic, page-tagged passages |
| Copy snippets into a generic chatbot | Use selected uploaded documents and return source pages |
| Prepare questions/notes manually | Generate practice quizzes, explanations, and notes |
| Track revision informally | Store quiz scores and learned/difficult flashcards |
| Store student assets in unrelated tools | Authenticate users and scope document records/vectors by owner |

## Architecture and system design

The component diagram and data flows are in [architecture.md](../architecture.md).

### Data flow

1. The student registers or signs in. Passwords are hashed; API access uses a signed bearer token.
2. A PDF upload is stored in the user's storage directory, and a document record is created.
3. PyPDF extracts each page; optional OCR runs only on pages with no extractable text. LangChain's recursive splitter creates overlapping chunks with filename, page, document ID, and start index metadata.
4. Hugging Face embeddings are stored in the user's Chroma collection. The document status is set to ready or failed with a visible error.
5. On a question, LangGraph routes through retrieval, answer generation, and evaluation. The answer API returns citations and persists both turns.
6. Summary, quiz, notes, flashcard, and general tutor tasks use task-specific graph nodes. Quiz answers are stored server-side and revealed only after submission.
7. SQL aggregates power the dashboard and preserve recent learning activity.

### Technology choices

- **LangChain:** standard document, prompt, model-provider, and embedding integrations.
- **LangGraph:** shared state and conditional routing between retrieval and learning agents.
- **Hugging Face sentence-transformers:** open embedding model can be configured independently from the generation LLM.
- **ChromaDB:** local persistent vector index with metadata filtering and user-separated collections.
- **FastAPI:** typed API contracts, request validation, bearer authentication, and generated Swagger/OpenAPI docs.
- **Streamlit:** rapid interactive student dashboard and study workflows in Python.
- **MySQL / SQLAlchemy:** relational account and learning records; local SQLite reduces setup friction.

## Modules and implementation

| Module | Responsibility |
|---|---|
| `app/core` | Environment configuration, logging, password hashing, and JWT |
| `app/db` | SQLAlchemy models, relational engine, and request sessions |
| `app/schemas` | Validated API payloads and responses |
| `app/services/documents.py` | PDF page extraction and chunk creation |
| `app/services/vector_store.py` | Embedding model, Chroma collections, vector retrieval/deletion |
| `app/services/ocr.py` | Optional per-page OCR integration |
| `app/services/llm.py` | Configurable OpenAI, Gemini, and OpenAI-compatible model construction |
| `app/agents/graph.py` | LangGraph retrieval, response, evaluation, summary, quiz, notes, and tutor nodes |
| `app/api/routes` | Authenticated REST resources and ownership checks |
| `frontend/app.py` | Dashboard, upload library, tutor, quizzes, notes, and flashcard UI |

## Requirements

### Software

- Python 3.11 recommended
- Git
- MySQL 8+ for deployed/shared data; SQLite for local development
- Selected LLM API key or OpenAI-compatible endpoint
- Internet access for the initial Hugging Face model download
- Optional OCR: Poppler and Tesseract, in addition to `requirements-ocr.txt`

### Hardware

For development, a modern dual-core CPU and 8 GB RAM is a practical minimum; 16 GB is more comfortable for Python dependencies and local embedding inference. A GPU is optional. Disk capacity depends on PDF volume and embedding index size. Hosted LLM generation requires outbound network access. Production sizing must be measured for the chosen model, concurrency, and file limits rather than inferred from the local setup.

## Installation and execution

Follow [README.md](../README.md) for exact PowerShell commands, environment variables, API routes, and GitHub instructions. Start FastAPI at port 8000 and Streamlit at port 8501. API documentation is served at `/docs`.

## Testing and results

Focused automated tests are in `tests/`. Run:

```powershell
pytest -q
```

Tests are designed to use an isolated SQLite database and avoid model API/network calls. Validate the RAG flow separately with a small rights-cleared PDF and a configured provider, as described in [deployment.md](./deployment.md). Do not report a passing result until the commands have run in the target environment.

Expected acceptance checks:

- Private endpoints reject requests without valid bearer tokens.
- Users cannot list, preview, query, or delete another user's documents.
- A readable PDF is indexed with correct page metadata.
- A supported question returns citations; an unsupported one is explicitly declined.
- Quiz choices are not exposed with the generated quiz; submitted attempts return score and explanations.
- Flashcard learned/difficult state and quiz history survive a backend restart when persistent storage/database are configured.

## Deployment and live URL

See [deployment.md](./deployment.md) for Render, persistent storage, MySQL, Streamlit hosting, and smoke-test instructions.

**Live API URL:** not deployed or verified.  
**Live Streamlit URL:** not deployed or verified.

Deployment success must be confirmed by an externally reachable health endpoint and the end-to-end checks; do not replace this statement with a guessed URL.

## Demonstration video storyboard

The timed recording script and narration are in [demo-storyboard.md](./demo-storyboard.md).

## Interview explanation

See [interview.md](./interview.md) for a plain-English project explanation and 30 technical questions with answers.

## Future enhancements

- Move PDF embedding and OCR to background workers with retryable jobs.
- Add database migrations, email verification, password reset, rate limits, and audit logging.
- Support more vector backends, hybrid search, reranking, and per-page previews.
- Add map-reduce summaries with configurable token budgets and richer chapter detection.
- Add teacher/classroom workspaces, accessible UI, and finer-grained privacy controls.
- Add anonymized evaluation datasets and regression measures for retrieval relevance, citation accuracy, and answer faithfulness.
- Add backup/restore automation for SQL and vector/PDF storage.

## Conclusion

EduMate AI demonstrates an end-to-end educational RAG workflow: user-owned PDF ingestion, semantic retrieval, cited generation, agent routing, study-content generation, and learning progress. The implementation separates the UI, API, graph, services, and persistence layers so that providers and deployment environments can be changed through configuration. Real-world deployment still requires configuring secrets, persistent services, and performing the documented external verification.
