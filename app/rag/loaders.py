from pathlib import Path

from bs4 import BeautifulSoup
from langchain_core.documents import Document

from app.core.exceptions import ValidationError


def load_document(path: Path, document_id: str, filename: str) -> list[Document]:
    suffix = path.suffix.lower()
    if suffix in {".txt", ".md", ".csv"}:
        text = path.read_text(encoding="utf-8", errors="ignore")
        return [_as_document(text, document_id, filename, page=None)]
    if suffix in {".html", ".htm"}:
        html = path.read_text(encoding="utf-8", errors="ignore")
        soup = BeautifulSoup(html, "lxml")
        for tag in soup(["script", "style", "noscript"]):
            tag.decompose()
        text = soup.get_text(separator="\n")
        return [_as_document(text, document_id, filename, page=None)]
    if suffix == ".pdf":
        return _load_pdf(path, document_id, filename)
    if suffix == ".docx":
        return _load_docx(path, document_id, filename)
    raise ValidationError(f"Unsupported file type: {suffix}")


def _load_pdf(path: Path, document_id: str, filename: str) -> list[Document]:
    from pypdf import PdfReader

    reader = PdfReader(str(path))
    documents: list[Document] = []
    for index, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        if text.strip():
            documents.append(_as_document(text, document_id, filename, page=index))
    if not documents:
        raise ValidationError(f"No extractable text found in {filename}")
    return documents


def _load_docx(path: Path, document_id: str, filename: str) -> list[Document]:
    from docx import Document as DocxDocument

    doc = DocxDocument(str(path))
    paragraphs = [paragraph.text.strip() for paragraph in doc.paragraphs if paragraph.text.strip()]
    text = "\n".join(paragraphs)
    if not text.strip():
        raise ValidationError(f"No extractable text found in {filename}")
    return [_as_document(text, document_id, filename, page=None)]


def _as_document(text: str, document_id: str, filename: str, page: int | None) -> Document:
    cleaned = "\n".join(line.rstrip() for line in text.splitlines()).strip()
    metadata = {
        "document_id": document_id,
        "filename": filename,
        "source": filename,
    }
    if page is not None:
        metadata["page"] = page
    return Document(page_content=cleaned, metadata=metadata)
