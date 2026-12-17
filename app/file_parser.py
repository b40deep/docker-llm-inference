"""Safe text extraction for supported inference attachments."""
from __future__ import annotations

import csv
import io
import json
from pathlib import PurePath

from docx import Document
from openpyxl import load_workbook
from pypdf import PdfReader

SUPPORTED_UPLOAD_EXTENSIONS = frozenset({".csv", ".docx", ".json", ".md", ".pdf", ".txt", ".xlsx"})


class UploadParseError(ValueError):
    """Raised when an uploaded file cannot be parsed into usable text."""


def parse_upload(filename: str, content: bytes) -> str:
    """Extract text from a supported upload without writing it to disk."""
    extension = PurePath(filename).suffix.lower()
    if extension not in SUPPORTED_UPLOAD_EXTENSIONS:
        supported = ", ".join(sorted(SUPPORTED_UPLOAD_EXTENSIONS))
        raise UploadParseError(f"Unsupported file type. Supported types: {supported}.")
    if not content:
        raise UploadParseError("The uploaded file is empty.")

    try:
        if extension in {".txt", ".md"}:
            text = content.decode("utf-8")
        elif extension == ".json":
            text = json.dumps(json.loads(content.decode("utf-8")), ensure_ascii=False, indent=2)
        elif extension == ".csv":
            text = _parse_csv(content)
        elif extension == ".pdf":
            text = _parse_pdf(content)
        elif extension == ".docx":
            text = _parse_docx(content)
        else:
            text = _parse_xlsx(content)
    except (UnicodeDecodeError, json.JSONDecodeError, ValueError, OSError) as error:
        raise UploadParseError("The uploaded file could not be read.") from error

    text = text.strip()
    if not text:
        raise UploadParseError("The uploaded file does not contain extractable text.")
    return text


def _parse_csv(content: bytes) -> str:
    rows = csv.reader(io.StringIO(content.decode("utf-8-sig")))
    return "\n".join("\t".join(row) for row in rows)


def _parse_pdf(content: bytes) -> str:
    return "\n\n".join(page.extract_text() or "" for page in PdfReader(io.BytesIO(content)).pages)


def _parse_docx(content: bytes) -> str:
    document = Document(io.BytesIO(content))
    paragraphs = [paragraph.text for paragraph in document.paragraphs if paragraph.text.strip()]
    tables = [
        "\n".join("\t".join(cell.text for cell in row.cells) for row in table.rows)
        for table in document.tables
    ]
    return "\n\n".join([*paragraphs, *filter(None, tables)])


def _parse_xlsx(content: bytes) -> str:
    workbook = load_workbook(io.BytesIO(content), read_only=True, data_only=True)
    try:
        sheets = []
        for worksheet in workbook.worksheets:
            rows = [
                "\t".join("" if cell is None else str(cell) for cell in row)
                for row in worksheet.iter_rows(values_only=True)
            ]
            sheets.append(f"[Sheet: {worksheet.title}]\n" + "\n".join(rows))
        return "\n\n".join(sheets)
    finally:
        workbook.close()
