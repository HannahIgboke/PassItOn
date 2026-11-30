"""Turn uploaded files into text the parser can work with."""
from __future__ import annotations

import io

import pdfplumber
from docx import Document

IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp", "image/heic", "image/heif"}
PDF_TYPES = {"application/pdf"}
DOCX_TYPES = {"application/vnd.openxmlformats-officedocument.wordprocessingml.document"}


def guess_mime(filename: str, declared: str | None) -> str:
    name = (filename or "").lower()
    if name.endswith(".pdf"):
        return "application/pdf"
    if name.endswith(".docx"):
        return next(iter(DOCX_TYPES))
    if name.endswith((".jpg", ".jpeg")):
        return "image/jpeg"
    if name.endswith(".png"):
        return "image/png"
    if name.endswith(".webp"):
        return "image/webp"
    if name.endswith((".heic", ".heif")):
        return "image/heic"
    return declared or "application/octet-stream"


def docx_to_text(data: bytes) -> str:
    """Paragraphs and tables, in document order, tables rendered as ' | ' rows."""
    doc = Document(io.BytesIO(data))
    out: list[str] = []
    body = doc.element.body
    for child in body.iterchildren():
        tag = child.tag.rsplit("}", 1)[-1]
        if tag == "p":
            text = "".join(t.text or "" for t in child.iter() if t.tag.endswith("}t")).strip()
            if text:
                out.append(text)
        elif tag == "tbl":
            for row in child.iter():
                if not row.tag.endswith("}tr"):
                    continue
                cells = []
                for cell in row.iter():
                    if cell.tag.endswith("}tc"):
                        txt = " ".join(
                            (t.text or "").strip() for t in cell.iter() if t.tag.endswith("}t")
                        ).strip()
                        cells.append(" ".join(txt.split()))
                if any(cells):
                    out.append(" | ".join(cells))
    return "\n".join(out)


def pdf_to_text(data: bytes) -> str:
    """Text layer of a PDF, tables as ' | ' rows when detectable. Empty for scanned PDFs."""
    out: list[str] = []
    with pdfplumber.open(io.BytesIO(data)) as pdf:
        for page in pdf.pages:
            tables = page.extract_tables() or []
            if tables:
                for table in tables:
                    for row in table:
                        cells = [" ".join((c or "").split()) for c in row]
                        if any(cells):
                            out.append(" | ".join(cells))
            else:
                text = page.extract_text() or ""
                out.extend(line for line in text.splitlines() if line.strip())
    return "\n".join(out)


def file_to_text(data: bytes, mime: str) -> str:
    if mime in DOCX_TYPES:
        return docx_to_text(data)
    if mime in PDF_TYPES:
        return pdf_to_text(data)
    return ""
