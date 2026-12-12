import os
import secrets
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

import streamlit as st
from fastapi import FastAPI
from starlette.routing import Mount

os.environ.setdefault("ENVIRONMENT", "streamlit")
os.environ.setdefault("LLM_PROVIDER", "gemini")
os.environ.setdefault("LLM_MODEL", "gemini-3.8-flash")

# Load Google API key from Streamlit Secrets
try:
    google_api_key = st.secrets.get("GOOGLE_API_KEY", "")
    if google_api_key:
        os.environ["GOOGLE_API_KEY"] = str(google_api_key).strip()
except Exception:
    pass

os.environ.setdefault("API_BASE_URL", f"http://127.0.0.1:{os.getenv('PORT', '8501')}")
if not os.environ.get("SECRET_KEY"):
    os.environ["SECRET_KEY"] = secrets.token_urlsafe(48)
if not os.environ.get("STREAMLIT_INTERNAL_API_KEY"):
    os.environ["STREAMLIT_INTERNAL_API_KEY"] = secrets.token_urlsafe(32)


def load_api_app() -> FastAPI:
    from app.main import create_api_app

    return create_api_app(api_prefix="")


api_app = load_api_app()


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    async with api_app.router.lifespan_context(api_app):
        yield


app = st.App(
    str(Path(__file__).parent.joinpath("frontend", "app.py").resolve()),
    routes=[Mount("/api", app=api_app)],
    lifespan=lifespan,
)
