from pathlib import Path

from app.services import documents as document_service


def test_pdf_extraction_preserves_page_metadata(monkeypatch):
    captured = []
    monkeypatch.setattr(document_service, "add_chunks", lambda user_id, document_id, chunks: captured.extend(chunks))
    sample = Path(__file__).resolve().parents[1] / "samples" / "sample_study.pdf"

    page_count, metadata = document_service.extract_and_index_pdf(sample, sample.name, 7, 42)

    assert page_count == 1
    assert metadata["page_count"] == 1
    assert metadata["title"] == sample.name
    assert captured
    assert captured[0].metadata["source"] == sample.name
    assert captured[0].metadata["page"] == 1
    assert captured[0].metadata["document_id"] == 42
