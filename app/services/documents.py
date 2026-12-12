from pathlib import Path
from typing import Any

from langchain_core.documents import Document as LCDocument
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader

from app.core.config import get_settings
from app.services.ocr import extract_page_with_ocr
from app.services.vector_store import add_chunks


def extract_and_index_pdf(path: Path, filename: str, user_id: int, document_id: int) -> tuple[int, dict[str, Any]]:
    reader = PdfReader(str(path))
    settings = get_settings()
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap,
        add_start_index=True,
    )
    chunks: list[LCDocument] = []
    for page_index, page in enumerate(reader.pages, start=1):
        text = (page.extract_text() or "").replace("\x00", " ").strip()
        if not text and settings.ocr_enabled:
            text = extract_page_with_ocr(path, page_index)
        if not text:
            continue
        page_doc = LCDocument(
            page_content=text,
            metadata={"source": filename, "page": page_index, "document_id": document_id},
        )
        chunks.extend(splitter.split_documents([page_doc]))
    add_chunks(user_id, document_id, chunks)
    pdf_info = reader.metadata
    metadata = {
        "title": (pdf_info.title if pdf_info else None) or filename,
        "author": pdf_info.author if pdf_info else None,
        "subject": pdf_info.subject if pdf_info else None,
        "creator": pdf_info.creator if pdf_info else None,
        "producer": pdf_info.producer if pdf_info else None,
        "page_count": len(reader.pages),
    }
    return len(reader.pages), metadata
