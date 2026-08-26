from io import BytesIO

import pytest
from pypdf import PdfWriter

from app.services.document_parser import parse_document


def test_parse_markdown() -> None:
    documents = parse_document("guide.md", b"# Title\n\ncontent")
    assert [doc.page_content for doc in documents] == ["# Title\n\ncontent"]
    assert documents[0].metadata["filename"] == "guide.md"


def test_parse_pdf() -> None:
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    buffer = BytesIO()
    writer.write(buffer)
    documents = parse_document("guide.pdf", buffer.getvalue())
    assert len(documents) == 1
    assert documents[0].metadata["filename"] == "guide.pdf"
    assert documents[0].metadata.get("page") == 0


def test_parse_unsupported_file() -> None:
    with pytest.raises(ValueError, match="仅支持"):
        parse_document("guide.xlsx", b"data")
