# Streamlit deployment

The Streamlit Cloud app serves the UI and the FastAPI endpoints from one process. No separate API host is required.

## Deploy on Streamlit Community Cloud

1. Select `SRIJABHAVANA/EduMate-AI`, branch `main`, and set the entry point to `streamlit_app.py`.
2. Keep Python 3.12 selected. The root `requirements.txt` installs the UI and backend packages.
3. In the app's Secrets settings, add the model provider key. Gemini is the default:

   ```toml
   GOOGLE_API_KEY = "your-key"
   ```

   Keep the key in Streamlit Secrets; never commit it or paste it into source code. To use OpenAI instead, set `LLM_PROVIDER = "openai"` and add `OPENAI_API_KEY`.
4. Remove `UI_PREVIEW_MODE` or set `UI_PREVIEW_MODE = "false"` to enable the backend-backed pages.
5. Open the app and check the dashboard. PDF, tutoring, quiz, notes, and flashcard actions need a valid provider key.

The ASGI entry point mounts FastAPI under `/api` and points the frontend at the same Streamlit server. If you run the UI directly with `frontend/app.py` during local development, set `API_BASE_URL` to your separate local API server.

## Storage and privacy

Each browser session receives a separate anonymous user, so its documents and progress are not shared with other visitors. This does not provide a reusable sign-in: the user cannot recover that anonymous account after the browser session is lost.

By default, the app uses local SQLite, Chroma, and uploaded files. Streamlit Community Cloud's local filesystem is not durable storage; files, vectors, and progress may disappear after a restart or rebuild. Persistent use requires a managed database and durable file/vector storage, configured through Streamlit Secrets. Do not upload sensitive documents until durable storage and a real sign-in flow are configured.
