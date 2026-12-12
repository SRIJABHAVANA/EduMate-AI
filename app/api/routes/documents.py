import logging
from pathlib import Path
from uuid import uuid4

from app.agents.graph import tutor_graph
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from starlette.concurrency import run_in_threadpool
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import get_settings
from app.db.models import Document, User
from app.db.session import get_db
from app.schemas.documents import DocumentResponse
from app.services.vector_store import delete_document_chunks

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/documents", tags=["documents"])


def _owned_document(db: Session, user_id: int, document_id: int) -> Document:
    document = db.query(Document).filter(
        Document.id == document_id,
        Document.owner_id == user_id,
    ).first()
    if document is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
    return document


@router.post("", response_model=list[DocumentResponse], status_code=status.HTTP_201_CREATED)
async def upload_documents(
    files: list[UploadFile] = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not files:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Select at least one PDF")
    settings = get_settings()
    upload_dir = settings.storage_dir / "uploads" / str(current_user.id)
    upload_dir.mkdir(parents=True, exist_ok=True)
    results = []

    for uploaded in files:
        filename = Path(uploaded.filename or "document.pdf").name
        if not filename.lower().endswith(".pdf") or uploaded.content_type not in {"application/pdf", "application/octet-stream"}:
            raise HTTPException(status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, detail=f"{filename} is not a PDF")
        content = await uploaded.read(settings.max_upload_mb * 1024 * 1024 + 1)
        if len(content) > settings.max_upload_mb * 1024 * 1024:
            raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail=f"{filename} exceeds the upload limit")

        stored_path = upload_dir / f"{uuid4().hex}.pdf"
        stored_path.write_bytes(content)
        document = Document(
            owner_id=current_user.id,
            filename=filename,
            stored_path=str(stored_path),
            status="processing",
        )
        db.add(document)
        db.commit()
        db.refresh(document)
        try:
            processed = await run_in_threadpool(
                tutor_graph.invoke,
                {
                    "task": "process_document",
                    "user_id": current_user.id,
                    "file_path": str(stored_path),
                    "filename": filename,
                    "document_id": document.id,
                },
            )
            document.page_count = processed["page_count"]
            document.pdf_metadata = processed["pdf_metadata"]
            document.status = "ready"
        except Exception as exc:
            logger.exception("Document processing failed for document_id=%s", document.id)
            document.status = "failed"
            document.error_message = str(exc)[:1000]
        db.commit()
        db.refresh(document)
        results.append(document)
        await uploaded.close()
    return results


@router.get("", response_model=list[DocumentResponse])
def list_documents(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return db.query(Document).filter(Document.owner_id == current_user.id).order_by(Document.created_at.desc()).all()


@router.get("/{document_id}/file")
def preview_document(
    document_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    document = _owned_document(db, current_user.id, document_id)
    path = Path(document.stored_path)
    if not path.is_file():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Stored PDF file is missing")
    return FileResponse(path, media_type="application/pdf", filename=document.filename, content_disposition_type="inline")


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(
    document_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    document = _owned_document(db, current_user.id, document_id)
    try:
        delete_document_chunks(current_user.id, document.id)
    except Exception as exc:
        logger.exception("Could not remove vectors for document_id=%s", document.id)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Could not remove indexed document data") from exc
    path = Path(document.stored_path)
    db.delete(document)
    db.commit()
    path.unlink(missing_ok=True)
    return None
