from pathlib import Path


def extract_page_with_ocr(path: Path, page_number: int) -> str:
    try:
        from pdf2image import convert_from_path
        import pytesseract
    except ImportError as exc:
        raise RuntimeError(
            "OCR is enabled but optional OCR packages are missing; install requirements-ocr.txt"
        ) from exc

    images = convert_from_path(
        str(path),
        first_page=page_number,
        last_page=page_number,
        fmt="png",
    )
    if not images:
        return ""
    return pytesseract.image_to_string(images[0]).strip()
