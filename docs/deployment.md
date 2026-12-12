# Deployment Guide

This guide describes a deployment path; it does not claim that a deployment has already been created. The live API/UI URL should be recorded only after the external smoke checks below pass.

## 1. Prepare persistent MySQL

Create a MySQL 8 database and application account with access limited to that database. Use TLS when supported by the host. Construct a SQLAlchemy-compatible URL:

```text
mysql+pymysql://USER:URL_ENCODED_PASSWORD@HOST:3306/DATABASE
```

Use a URL-encoded password and store the URL only in the backend provider's secret environment configuration.

## 2. Deploy the FastAPI service to Render

1. Push the project to a private or public GitHub repository after checking that `.env`, storage, and credentials are excluded.
2. In Render, create a Blueprint from the repository. `render.yaml` defines the API service, health check, and `/var/data` persistent disk.
3. Configure `DATABASE_URL`, a random `SECRET_KEY`, `LLM_PROVIDER`, provider model, and the matching provider key. Set the required environment variables in Render's secret settings, not in source.
4. Configure `CORS_ORIGINS` to the exact Streamlit origin. If deploying Streamlit under a custom domain, use that domain, not a wildcard.
5. Confirm the Render persistent disk is mounted at `/var/data` and set `STORAGE_DIR=/var/data`. Chroma files and uploaded PDFs are stored there.
6. Wait for `/health` to return HTTP 200 and `/docs` to load.

Persistent disks and managed MySQL may not be included in a free tier. Verify current provider pricing/limits and backup policies before uploading student data.

## 3. Deploy Streamlit

Deploy `frontend/app.py` using Streamlit Community Cloud or another Streamlit-capable host:

1. Select the repository and set the app entry point to `frontend/app.py`.
2. Set `API_BASE_URL` to the HTTPS API origin, e.g. `https://YOUR-API.onrender.com`.
3. Add no provider keys to the frontend. The frontend calls the API; all LLM secrets remain on the backend.
4. Add the Streamlit origin to backend `CORS_ORIGINS`, redeploy, and check browser network requests for CORS errors.

For a UI-only Community Cloud preview with no API deployment, set this in the app's Secrets field:

```toml
UI_PREVIEW_MODE = "true"
```

Preview mode shows clearly labeled sample dashboard data and disables backend-dependent actions. It does not provide sign-in, PDF processing, tutoring, quizzes, notes, or saved progress. Remove this setting only after a public API is available and `API_BASE_URL` is configured.

The local demo-session endpoint is only for loopback development and is disabled whenever `ENVIRONMENT=production`. Keep the production environment set explicitly; do not expose the development API to a network.

For other hosting providers, use Python 3.11, install `requirements.txt`, run `streamlit run frontend/app.py --server.address 0.0.0.0 --server.port $PORT`, and provide `API_BASE_URL` as a secret/environment variable.

## 4. External verification checklist

Use the real deployed URL; replace placeholders only after deployment:

```powershell
curl.exe -i https://YOUR-API/health
curl.exe -i https://YOUR-API/openapi.json
```

Then verify through Swagger/UI:

1. Register a test student and log in.
2. Upload a small, rights-cleared PDF and confirm `status=ready`.
3. Ask a question answered on a known page; verify answer citations and source page.
4. Ask something absent from the PDF; verify the system declines to infer unsupported PDF facts.
5. Generate and submit a quiz; verify score, explanations, and persistent attempt history.
6. Generate notes/cards; toggle learned/difficult and reload to check persistence.
7. Restart/redeploy the API and confirm the uploaded PDF and vector index remain present.
8. Check logs, CORS, authentication, and all user-specific access boundaries.

Record the API and UI URLs, UTC verification time, provider/model, persistent-disk configuration, and test outcomes in the final submission only after each check has been performed. Do not use production student data for smoke testing.
