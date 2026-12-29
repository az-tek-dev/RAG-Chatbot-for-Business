import logging
from collections.abc import AsyncIterator

from langchain_core.documents import Document
from langchain_core.output_parsers import StrOutputParser

from app.config import Settings
from app.models.schemas import Citation
from app.rag.prompts import ANSWER_PROMPT, REWRITE_PROMPT
from app.rag.providers import build_chat_model, build_embeddings
from app.rag.vectorstore import VectorStore

logger = logging.getLogger(__name__)


class RAGPipeline:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.embeddings = build_embeddings(settings)
        self.llm = build_chat_model(settings)
        self.vector_store = VectorStore(settings, self.embeddings)
        self.answer_chain = ANSWER_PROMPT | self.llm | StrOutputParser()
        self.rewrite_chain = REWRITE_PROMPT | self.llm | StrOutputParser()

    def rewrite_query(self, question: str, history: str) -> str:
        if not self.settings.enable_query_rewrite or not history.strip():
            return question
        try:
            rewritten = self.rewrite_chain.invoke({"history": history, "question": question})
            return rewritten.strip() or question
        except Exception:
            logger.exception("Query rewrite failed; using the original question")
            return question

    def retrieve(
        self,
        tenant_id: str,
        knowledge_base_id: str,
        query: str,
    ) -> list[tuple[Document, float]]:
        try:
            return self.vector_store.similarity_search(tenant_id, knowledge_base_id, query)
        except Exception:
            logger.exception("Retrieval failed for knowledge base %s", knowledge_base_id)
            return []

    def format_context(self, hits: list[tuple[Document, float]]) -> str:
        if not hits:
            return "No relevant documents were retrieved."
        blocks: list[str] = []
        for doc, score in hits:
            filename = doc.metadata.get("filename", "unknown")
            chunk_index = doc.metadata.get("chunk_index", 0)
            page = doc.metadata.get("page")
            page_label = f", page {page}" if page else ""
            blocks.append(
                f"[{filename} #{chunk_index}{page_label} | score={score:.3f}]\n{doc.page_content}"
            )
        return "\n\n".join(blocks)

    def to_citations(self, hits: list[tuple[Document, float]]) -> list[Citation]:
        citations: list[Citation] = []
        for doc, score in hits:
            snippet = doc.page_content.strip().replace("\n", " ")
            citations.append(
                Citation(
                    document_id=str(doc.metadata.get("document_id", "")),
                    filename=str(doc.metadata.get("filename", "unknown")),
                    chunk_index=int(doc.metadata.get("chunk_index", 0)),
                    score=round(float(score), 4),
                    snippet=snippet[:280],
                    page=doc.metadata.get("page"),
                )
            )
        return citations

    def generate(
        self,
        question: str,
        history: str,
        hits: list[tuple[Document, float]],
    ) -> str:
        context = self.format_context(hits)
        return self.answer_chain.invoke(
            {
                "app_name": self.settings.app_name,
                "history": history or "None",
                "context": context,
                "question": question,
            }
        )

    async def stream_generate(
        self,
        question: str,
        history: str,
        hits: list[tuple[Document, float]],
    ) -> AsyncIterator[str]:
        context = self.format_context(hits)
        async for chunk in self.answer_chain.astream(
            {
                "app_name": self.settings.app_name,
                "history": history or "None",
                "context": context,
                "question": question,
            }
        ):
            if chunk:
                yield chunk
