import json
from io import BytesIO

from docx import Document
from openpyxl import Workbook

from app.file_parser import UploadParseError, parse_upload


def test_parse_plain_text():
    assert parse_upload("notes.txt", b"A useful note.") == "A useful note."


def test_parse_json_formats_content():
    assert parse_upload("data.json", json.dumps({"item": 1}).encode()) == '{\n  "item": 1\n}'


def test_parse_docx_includes_paragraphs():
    document = Document()
    document.add_paragraph("Document body")
    content = BytesIO()
    document.save(content)

    assert parse_upload("report.docx", content.getvalue()) == "Document body"


def test_parse_xlsx_includes_sheets_and_cells():
    workbook = Workbook()
    worksheet = workbook.active
    worksheet.title = "Summary"
    worksheet.append(["Name", "Score"])
    worksheet.append(["Ada", 10])
    content = BytesIO()
    workbook.save(content)

    assert parse_upload("scores.xlsx", content.getvalue()) == "[Sheet: Summary]\nName\tScore\nAda\t10"


def test_rejects_unsupported_or_empty_uploads():
    try:
        parse_upload("archive.zip", b"content")
    except UploadParseError as error:
        assert "Unsupported" in str(error)
    else:
        raise AssertionError("Expected an unsupported file type to be rejected")

    try:
        parse_upload("notes.txt", b"")
    except UploadParseError as error:
        assert "empty" in str(error)
    else:
        raise AssertionError("Expected an empty file to be rejected")
