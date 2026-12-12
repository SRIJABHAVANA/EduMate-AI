from pathlib import Path


def create_pdf(output: Path) -> None:
    lines = [
        "EduMate AI Sample Study Notes",
        "Photosynthesis converts light energy into chemical energy in green plants.",
        "Chlorophyll absorbs light, mainly in the blue and red regions of the spectrum.",
        "The overall process uses carbon dioxide and water to produce glucose and oxygen.",
        "A simplified equation is: 6 CO2 + 6 H2O + light -> C6H12O6 + 6 O2.",
        "Photosynthesis takes place in chloroplasts, especially in leaf cells.",
        "This synthetic sample is provided for local application testing.",
    ]

    def pdf_text(value: str) -> str:
        return value.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")

    commands = ["BT", "/F1 12 Tf", "50 740 Td", "18 TL"]
    for line in lines:
        commands.append(f"({pdf_text(line)}) Tj")
        commands.append("T*")
    commands.append("ET")
    stream = ("\n".join(commands) + "\n").encode("ascii")
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
        b"/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        b"<< /Length " + str(len(stream)).encode("ascii") + b" >>\nstream\n" + stream + b"endstream",
    ]

    output.parent.mkdir(parents=True, exist_ok=True)
    pdf = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for index, body in enumerate(objects, start=1):
        offsets.append(len(pdf))
        pdf.extend(f"{index} 0 obj\n".encode("ascii"))
        pdf.extend(body)
        pdf.extend(b"\nendobj\n")
    xref_offset = len(pdf)
    pdf.extend(f"xref\n0 {len(offsets)}\n".encode("ascii"))
    pdf.extend(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        pdf.extend(f"{offset:010d} 00000 n \n".encode("ascii"))
    pdf.extend(
        (
            f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\n"
            f"startxref\n{xref_offset}\n%%EOF\n"
        ).encode("ascii")
    )
    output.write_bytes(pdf)


if __name__ == "__main__":
    create_pdf(Path(__file__).resolve().parents[1] / "samples" / "sample_study.pdf")
