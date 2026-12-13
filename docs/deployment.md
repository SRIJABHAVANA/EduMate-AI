# Streamlit deployment

The Streamlit Cloud app serves the UI and the FastAPI endpoints from one process. No separate API host is required.

## Deploy on Streamlit Community Cloud

1. Select `SRIJABHAVANA/EduMate-AI`, branch `main`, and set the entry point to `streamlit_app.py`.
2. Keep Python 3.12 selected. The root `requirements.txt` installs the UI and backend packages.
3. In the app's Secrets settings, configure a model provider. For Groq:

   ```toml
   LLM_PROVIDER = "groq"
   LLM_MODEL = "openai/gpt-oss-20b"
   LLM_BASE_URL = "https://api.groq.com/openai/v1"
   LLM_API_KEY = "your-rotated-groq-key"
   ```

   Keep provider keys in Streamlit Secrets; never commit them or paste them into source code. For Gemini, set `LLM_PROVIDER = "gemini"`, `LLM_MODEL = "gemini-3.8-flash"`, and `GOOGLE_API_KEY`. For OpenAI, set `LLM_PROVIDER = "openai"` and `OPENAI_API_KEY`. The `streamlit_app.py` entry point loads these provider settings from Streamlit Secrets before starting FastAPI.
4. Remove `UI_PREVIEW_MODE` or set `UI_PREVIEW_MODE = "false"` to enable the backend-backed pages.
5. Open the app and check the dashboard. PDF, tutoring, quiz, notes, and flashcard actions need a valid provider key.

The ASGI entry point mounts FastAPI under `/api` and points the frontend at the same Streamlit server. If you run the UI directly with `frontend/app.py` during local development, set `API_BASE_URL` to your separate local API server.

## Storage and privacy

Each browser session receives a separate anonymous user, so its documents and progress are not shared with other visitors. This does not provide a reusable sign-in: the user cannot recover that anonymous account after the browser session is lost.

By default, the app uses local SQLite, Chroma, and uploaded files. Streamlit Community Cloud's local filesystem is not durable storage; files, vectors, and progress may disappear after a restart or rebuild. Persistent use requires a managed database and durable file/vector storage, configured through Streamlit Secrets. Do not upload sensitive documents until durable storage and a real sign-in flow are configured.
