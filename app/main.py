import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

from app.api.routes import auth, documents, tutor
from app.core.config import get_settings
from app.core.logging import configure_logging
from app.db import models
from app.db.session import Base, engine

configure_logging()
logger = logging.getLogger(__name__)
settings = get_settings()


def create_api_app(*, api_prefix: str = "/api") -> FastAPI:
    @asynccontextmanager
    async def lifespan(_: FastAPI):
        settings.storage_dir.mkdir(parents=True, exist_ok=True)
        Base.metadata.create_all(bind=engine)
        yield

    api = FastAPI(
        title=settings.app_name,
        description="A document-grounded AI study companion with LangGraph learning workflows.",
        version="1.0.0",
        lifespan=lifespan,
    )
    api.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    api.include_router(auth.router, prefix=api_prefix)
    api.include_router(documents.router, prefix=api_prefix)
    api.include_router(tutor.router, prefix=api_prefix)

    @api.get("/health", tags=["health"])
    def health():
        return {"status": "ok", "service": settings.app_name}

    @api.exception_handler(SQLAlchemyError)
    async def database_error_handler(_: Request, exc: SQLAlchemyError):
        logger.exception("Database request failed", exc_info=exc)
        return JSONResponse(status_code=500, content={"detail": "A database operation failed"})

    return api


app = create_api_app()
