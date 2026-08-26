import os
import tempfile
from pathlib import Path

from langchain_community.document_loaders import Docx2txtLoader, PyPDFLoader, TextLoader
from langchain_core.document_loaders import BaseLoader
from langchain_core.documents import Document


def parse_document(filename: str, content: bytes) -> list[Document]:
    """使用 LangChain 1.x 文档加载器解析上传文件，返回 Document 列表。"""
    suffix = Path(filename).suffix.lower()

    if suffix in {".md", ".markdown", ".txt"}:

        def make_loader(path: str) -> BaseLoader:
            return TextLoader(path, encoding="utf-8", autodetect_encoding=True)

    elif suffix == ".pdf":
        make_loader = PyPDFLoader
    elif suffix == ".docx":
        make_loader = Docx2txtLoader
    else:
        raise ValueError("仅支持 PDF、Markdown、TXT 和 DOCX 文件")

    # 加载器基于文件路径工作，将上传字节写入临时文件后加载
    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
        tmp.write(content)
        tmp_path = tmp.name
    try:
        documents = make_loader(tmp_path).load()
    finally:
        os.unlink(tmp_path)

    for document in documents:
        # 去掉临时文件路径，保留原始文件名和加载器元数据（如 PDF 页码）
        document.metadata.pop("source", None)
        document.metadata["filename"] = filename
    return documents
