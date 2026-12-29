import json
import uuid
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import NotFoundError
from app.db.models import Conversation, Message
from app.models.schemas import Citation, ConversationOut, MessageOut


class ConversationService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_or_create(
        self,
        tenant_id: str,
        knowledge_base_id: str,
        conversation_id: str | None,
        first_message: str,
    ) -> Conversation:
        if conversation_id:
            conversation = await self.get(tenant_id, conversation_id)
            if conversation.knowledge_base_id != knowledge_base_id:
                raise NotFoundError("Conversation does not belong to this knowledge base")
            return conversation

        now = datetime.now(timezone.utc)
        title = first_message.strip().replace("\n", " ")[:80] or "New conversation"
        conversation = Conversation(
            id=str(uuid.uuid4()),
            tenant_id=tenant_id,
            knowledge_base_id=knowledge_base_id,
            title=title,
            created_at=now,
            updated_at=now,
        )
        self.session.add(conversation)
        await self.session.commit()
        await self.session.refresh(conversation)
        return conversation

    async def get(self, tenant_id: str, conversation_id: str) -> Conversation:
        result = await self.session.execute(
            select(Conversation)
            .options(selectinload(Conversation.messages))
            .where(
                Conversation.id == conversation_id,
                Conversation.tenant_id == tenant_id,
            )
        )
        conversation = result.scalar_one_or_none()
        if conversation is None:
            raise NotFoundError("Conversation not found")
        return conversation

    async def list(self, tenant_id: str, knowledge_base_id: str | None = None) -> list[ConversationOut]:
        stmt = select(Conversation).where(Conversation.tenant_id == tenant_id)
        if knowledge_base_id:
            stmt = stmt.where(Conversation.knowledge_base_id == knowledge_base_id)
        stmt = stmt.order_by(Conversation.updated_at.desc())
        result = await self.session.execute(stmt)
        return [self._to_out(item, include_messages=False) for item in result.scalars().all()]

    async def history_text(self, conversation: Conversation, max_turns: int) -> str:
        messages = conversation.messages[-max_turns * 2 :] if conversation.messages else []
        lines = [f"{message.role}: {message.content}" for message in messages]
        return "\n".join(lines)

    async def add_message(
        self,
        conversation: Conversation,
        role: str,
        content: str,
        citations: list[Citation] | None = None,
    ) -> Message:
        message = Message(
            id=str(uuid.uuid4()),
            conversation_id=conversation.id,
            role=role,
            content=content,
            citations_json=json.dumps([item.model_dump() for item in citations or []]),
        )
        conversation.updated_at = datetime.now(timezone.utc)
        self.session.add(message)
        await self.session.commit()
        await self.session.refresh(message)
        return message

    async def delete(self, tenant_id: str, conversation_id: str) -> None:
        conversation = await self.get(tenant_id, conversation_id)
        await self.session.delete(conversation)
        await self.session.commit()

    def _to_out(self, conversation: Conversation, include_messages: bool = True) -> ConversationOut:
        messages: list[MessageOut] = []
        if include_messages:
            for message in conversation.messages:
                citations = [Citation(**item) for item in json.loads(message.citations_json or "[]")]
                messages.append(
                    MessageOut(
                        id=message.id,
                        role=message.role,
                        content=message.content,
                        citations=citations,
                        created_at=message.created_at,
                    )
                )
        return ConversationOut(
            id=conversation.id,
            knowledge_base_id=conversation.knowledge_base_id,
            title=conversation.title,
            created_at=conversation.created_at,
            updated_at=conversation.updated_at,
            messages=messages,
        )

    async def get_out(self, tenant_id: str, conversation_id: str) -> ConversationOut:
        conversation = await self.get(tenant_id, conversation_id)
        return self._to_out(conversation, include_messages=True)
