# EduMate AI

EduMate AI is a multi-agent study assistant for private, page-cited PDF question answering, summaries, quizzes, notes, flashcards, and general tutoring. It uses FastAPI, Streamlit, LangChain/LangGraph, Hugging Face sentence-transformer embeddings, ChromaDB, and SQLAlchemy with MySQL support.

## Architecture and capabilities

See [architecture.md](./architecture.md) for the architecture diagram, components, and request flows.

- Multi-PDF uploads, processing status, authenticated PDF preview/download/delete, PyPDF page extraction, chunking, and per-user Chroma collections.
- Retrieval-augmented answers cite source file/page, persist conversational turns, and decline unsupported document questions.
- LangGraph routes requests to retrieval, answer/evaluation, summarization, quiz, notes, flashcard, and general tutor nodes.
- OpenAI, Google Gemini, Groq, and OpenAI-compatible Llama servers are selected with environment variables.
- JWT authentication and user-owned resources; SQL stores accounts, document metadata, conversation history, quiz attempts, and flashcards.
- Local development uses a shared demo profile to skip the sign-in screen. The API still requires bearer tokens; demo-session issuance is limited to loopback clients and disabled in production.
- Optional OCR for scanned PDFs. It requires the packages in `requirements-ocr.txt` plus Poppler and Tesseract installed on the host.
- Streamlit dashboard with metrics, recent activity, PDF library, tutor, quizzes, notes, and revision cards.

## Requirements

- Python 3.11 (recommended)
- MySQL 8+ for a shared/production deployment; SQLite is the local-development default.
- An API key for the selected hosted model, or a running OpenAI-compatible Llama endpoint.
- Persistent writable storage for uploaded PDFs and Chroma data in deployed environments.

## Run locally (Windows PowerShell)

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `.env`: set a private `SECRET_KEY` and configure one model provider:

```dotenv
LLM_PROVIDER=openai
LLM_MODEL=gpt-4o-mini
OPENAI_API_KEY=your-key
```

For Gemini, set `LLM_PROVIDER=gemini`, `LLM_MODEL=gemini-3.8-flash`, and `GOOGLE_API_KEY`. For Groq, set `LLM_PROVIDER=groq`, `LLM_MODEL` to a model available to your account, `LLM_BASE_URL=https://api.groq.com/openai/v1`, and `LLM_API_KEY`. For a self-hosted Llama server, set `LLM_PROVIDER=llama`, `LLM_MODEL` to its served model name, `LLM_BASE_URL` to its OpenAI-compatible `/v1` endpoint, and `LLM_API_KEY` if required. Do not commit `.env`.

Run the API and UI in separate PowerShell terminals:

```powershell
.\.venv\Scripts\Activate.ps1
uvicorn app.main:app --reload
```

```powershell
.\.venv\Scripts\Activate.ps1
streamlit run frontend/app.py
```

Open `http://localhost:8501`. FastAPI's Swagger UI is at `http://localhost:8000/docs`; health check: `http://localhost:8000/health`. On first PDF ingestion, Hugging Face downloads the configured embedding model. This can take a few minutes and requires network access.

### MySQL configuration

Create a database and user, then set a SQLAlchemy URL in `.env`:

```dotenv
DATABASE_URL=mysql+pymysql://edumate_user:URL_ENCODED_PASSWORD@localhost:3306/edumate
```

URL-encode special characters in the password. SQLAlchemy creates the initial tables at API startup. For schema evolution in an established deployment, add and apply database migrations before upgrading application code.

### Optional OCR

Install `requirements-ocr.txt`, install the Poppler utilities and Tesseract OCR engine for your OS, then set `OCR_ENABLED=true`. OCR is attempted only for pages with no extractable text. If OCR dependencies or system binaries are unavailable, processing reports an explicit error.

## API overview

All private routes require `Authorization: Bearer <access_token>`.

| Route | Purpose |
|---|---|
| `POST /api/auth/register`, `POST /api/auth/login` | Account creation and OAuth2-compatible password login |
| `POST /api/documents` | Upload one or more PDFs |
| `GET /api/documents`, `GET /api/documents/{id}/file`, `DELETE /api/documents/{id}` | List, preview/download, and delete owned PDFs |
| `POST /api/tutor/ask`, `POST /api/tutor/explain` | Document RAG and general tutoring |
| `POST /api/tutor/summary`, `POST /api/tutor/notes` | Study summaries and exam notes |
| `POST /api/tutor/quiz`, `POST /api/tutor/quiz/{id}/submit` | Generate and score 5/10/20-question MCQ quizzes |
| `POST /api/tutor/flashcards`, `GET/PATCH /api/tutor/flashcards` | Generate and track revision cards |
| `GET /api/tutor/history`, `GET /api/tutor/progress` | Conversation history and dashboard learning metrics |

Swagger UI at `/docs` lists request and response schemas. Quiz correct answers are intentionally withheld until submission.

## Tests

```powershell
pytest -q
```

Tests use an isolated SQLite database and do not call an LLM or download embeddings. The first end-to-end PDF/vector/LLM flow requires valid provider configuration and a downloaded embedding model.
The synthetic, rights-cleared upload fixture is `samples/sample_study.pdf`; regenerate it with `python scripts/create_sample_pdf.py`.

## GitHub setup

This project is hosted at [SRIJABHAVANA/EduMate-AI](https://github.com/SRIJABHAVANA/EduMate-AI). Clone it with:

```powershell
git clone https://github.com/SRIJABHAVANA/EduMate-AI.git
Set-Location EduMate-AI
```

Keep `.env`, local databases, uploaded PDFs, and Chroma data out of commits. The repository's `.gitignore` excludes these local files.

## Deployment

Deployment steps and configuration are in [docs/deployment.md](./docs/deployment.md). `render.yaml` describes the FastAPI service and persistent disk. Deploy the Streamlit app separately (for example, Streamlit Community Cloud), setting `API_BASE_URL` to the backend URL and configuring the backend's `CORS_ORIGINS`.

**No public deployment URL has been provisioned or verified for this workspace.** Do not present a URL as live until both services are deployed and checked using the documented smoke tests.

## Submission package

- [Project submission and report](./docs/submission.md)
- [30 technical interview questions and answers](./docs/interview.md)
- [Demo video storyboard and recording script](./docs/demo-storyboard.md)
- [Deployment guide](./docs/deployment.md)

## Limitations

- SQLite is for local development; production should use managed MySQL.
- Scanned-PDF OCR is optional and depends on host-installed system tools.
- Chroma and uploaded files need a persistent disk; ephemeral container storage is not durable.
- Model output quality and cost depend on the configured provider and selected model.
- No live hosted URL is included because deployment has not been performed or externally verified.
