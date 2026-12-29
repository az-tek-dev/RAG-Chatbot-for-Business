from langchain_core.documents import Document

from app.config import Settings
from app.rag.chunking import split_documents


def test_split_documents_adds_chunk_index():
    settings = Settings(chunk_size=80, chunk_overlap=10)
    documents = [
        Document(
            page_content="DemoDesk billing is monthly or annually. " * 12,
            metadata={"document_id": "doc-1", "filename": "billing.md"},
        )
    ]
    chunks = split_documents(documents, settings)
    assert len(chunks) > 1
    assert chunks[0].metadata["chunk_index"] == 0
    assert chunks[-1].metadata["chunk_index"] == len(chunks) - 1
    assert all(chunk.metadata["filename"] == "billing.md" for chunk in chunks)
