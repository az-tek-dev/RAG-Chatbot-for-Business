from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings

from app.config import Settings


def collection_name(tenant_id: str, knowledge_base_id: str) -> str:
    safe_tenant = "".join(ch if ch.isalnum() else "_" for ch in tenant_id)
    safe_kb = "".join(ch if ch.isalnum() else "_" for ch in knowledge_base_id)
    return f"kb_{safe_tenant}_{safe_kb}"[:63]


class VectorStore:
    def __init__(self, settings: Settings, embeddings: Embeddings) -> None:
        self.settings = settings
        self.embeddings = embeddings

    def _store(self, tenant_id: str, knowledge_base_id: str) -> Chroma:
        return Chroma(
            collection_name=collection_name(tenant_id, knowledge_base_id),
            embedding_function=self.embeddings,
            persist_directory=self.settings.chroma_persist_dir,
        )

    def add_chunks(
        self,
        tenant_id: str,
        knowledge_base_id: str,
        chunks: list[Document],
    ) -> int:
        if not chunks:
            return 0
        store = self._store(tenant_id, knowledge_base_id)
        ids = [
            f"{chunk.metadata.get('document_id')}:{chunk.metadata.get('chunk_index')}"
            for chunk in chunks
        ]
        store.add_documents(chunks, ids=ids)
        return len(chunks)

    def delete_document(self, tenant_id: str, knowledge_base_id: str, document_id: str) -> None:
        store = self._store(tenant_id, knowledge_base_id)
        store.delete(where={"document_id": document_id})

    def delete_knowledge_base(self, tenant_id: str, knowledge_base_id: str) -> None:
        store = self._store(tenant_id, knowledge_base_id)
        store.delete_collection()

    def similarity_search(
        self,
        tenant_id: str,
        knowledge_base_id: str,
        query: str,
    ) -> list[tuple[Document, float]]:
        store = self._store(tenant_id, knowledge_base_id)
        if self.settings.retrieval_mmr:
            docs = store.max_marginal_relevance_search(
                query,
                k=self.settings.retrieval_top_k,
                fetch_k=self.settings.retrieval_fetch_k,
            )
            scored = store.similarity_search_with_relevance_scores(query, k=self.settings.retrieval_fetch_k)
            score_map = {
                (
                    doc.metadata.get("document_id"),
                    doc.metadata.get("chunk_index"),
                    doc.page_content[:80],
                ): score
                for doc, score in scored
            }
            results: list[tuple[Document, float]] = []
            for doc in docs:
                key = (
                    doc.metadata.get("document_id"),
                    doc.metadata.get("chunk_index"),
                    doc.page_content[:80],
                )
                score = float(score_map.get(key, 0.0))
                if score >= self.settings.retrieval_score_threshold or not scored:
                    results.append((doc, score))
            return results[: self.settings.retrieval_top_k]

        scored = store.similarity_search_with_relevance_scores(
            query,
            k=self.settings.retrieval_top_k,
        )
        return [
            (doc, float(score))
            for doc, score in scored
            if float(score) >= self.settings.retrieval_score_threshold
        ]
