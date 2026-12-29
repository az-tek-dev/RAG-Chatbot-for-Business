from collections.abc import AsyncIterator

from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings
from app.models.schemas import ChatRequest, ChatResponse
from app.rag.pipeline import RAGPipeline
from app.services.conversation import ConversationService
from app.services.knowledge_base import KnowledgeBaseService


class ChatService:
    def __init__(
        self,
        session: AsyncSession,
        settings: Settings,
        pipeline: RAGPipeline,
    ) -> None:
        self.session = session
        self.settings = settings
        self.pipeline = pipeline
        self.conversations = ConversationService(session)
        self.knowledge_bases = KnowledgeBaseService(session, pipeline.vector_store)

    async def answer(self, tenant_id: str, payload: ChatRequest) -> ChatResponse:
        await self.knowledge_bases.get(tenant_id, payload.knowledge_base_id)
        conversation = await self.conversations.get_or_create(
            tenant_id,
            payload.knowledge_base_id,
            payload.conversation_id,
            payload.message,
        )
        conversation = await self.conversations.get(tenant_id, conversation.id)
        history = await self.conversations.history_text(conversation, self.settings.max_history_turns)
        rewritten = self.pipeline.rewrite_query(payload.message, history)
        hits = self.pipeline.retrieve(tenant_id, payload.knowledge_base_id, rewritten)
        answer = self.pipeline.generate(payload.message, history, hits)
        citations = self.pipeline.to_citations(hits)

        await self.conversations.add_message(conversation, "user", payload.message)
        await self.conversations.add_message(conversation, "assistant", answer, citations)

        return ChatResponse(
            conversation_id=conversation.id,
            answer=answer,
            citations=citations,
            rewritten_query=rewritten if rewritten != payload.message else None,
            retrieved_chunks=len(hits),
        )

    async def stream(self, tenant_id: str, payload: ChatRequest) -> AsyncIterator[dict]:
        await self.knowledge_bases.get(tenant_id, payload.knowledge_base_id)
        conversation = await self.conversations.get_or_create(
            tenant_id,
            payload.knowledge_base_id,
            payload.conversation_id,
            payload.message,
        )
        conversation = await self.conversations.get(tenant_id, conversation.id)
        history = await self.conversations.history_text(conversation, self.settings.max_history_turns)
        rewritten = self.pipeline.rewrite_query(payload.message, history)
        hits = self.pipeline.retrieve(tenant_id, payload.knowledge_base_id, rewritten)
        citations = self.pipeline.to_citations(hits)

        yield {
            "event": "meta",
            "data": {
                "conversation_id": conversation.id,
                "rewritten_query": rewritten if rewritten != payload.message else None,
                "citations": [item.model_dump() for item in citations],
                "retrieved_chunks": len(hits),
            },
        }

        parts: list[str] = []
        async for token in self.pipeline.stream_generate(payload.message, history, hits):
            parts.append(token)
            yield {"event": "token", "data": {"text": token}}

        answer = "".join(parts).strip()
        await self.conversations.add_message(conversation, "user", payload.message)
        await self.conversations.add_message(conversation, "assistant", answer, citations)
        yield {"event": "done", "data": {"conversation_id": conversation.id, "answer": answer}}
