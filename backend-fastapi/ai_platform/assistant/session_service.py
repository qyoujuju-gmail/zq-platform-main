"""全局助手会话服务"""
from __future__ import annotations

from typing import List, Optional

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ai_platform.assistant.assistant_model import (
    AssistantConversation,
    AssistantMessage,
)


class AssistantSessionService:
    def __init__(self, db: AsyncSession):
        self._db = db

    async def create_conversation(
        self,
        user_id: str,
        *,
        agent_id: str = "builtin.platform",
        model_id: Optional[str] = None,
        title: str = "",
    ) -> AssistantConversation:
        conv = AssistantConversation(
            user_id=user_id,
            agent_id=agent_id,
            model_id=model_id,
            title=title or "",
            message_count=0,
            total_tokens=0,
            extra_data={},
        )
        self._db.add(conv)
        await self._db.flush()
        return conv

    async def get_conversation(
        self, conversation_id: str, user_id: str
    ) -> Optional[AssistantConversation]:
        result = await self._db.execute(
            select(AssistantConversation).where(
                AssistantConversation.id == conversation_id,
                AssistantConversation.user_id == user_id,
                AssistantConversation.is_deleted == False,  # noqa: E712
            )
        )
        return result.scalar_one_or_none()

    async def list_conversations(
        self, user_id: str, limit: int = 50
    ) -> List[AssistantConversation]:
        result = await self._db.execute(
            select(AssistantConversation)
            .where(
                AssistantConversation.user_id == user_id,
                AssistantConversation.is_deleted == False,  # noqa: E712
            )
            .order_by(AssistantConversation.sys_update_datetime.desc())
            .limit(limit)
        )
        return list(result.scalars().all())

    async def soft_delete_conversation(
        self, conversation_id: str, user_id: str
    ) -> bool:
        conv = await self.get_conversation(conversation_id, user_id)
        if not conv:
            return False
        conv.is_deleted = True
        await self._db.flush()
        return True

    async def _next_message_sort(self, conversation_id: str) -> int:
        result = await self._db.execute(
            select(func.coalesce(func.max(AssistantMessage.sort), 0)).where(
                AssistantMessage.conversation_id == conversation_id,
                AssistantMessage.is_deleted == False,  # noqa: E712
            )
        )
        return int(result.scalar() or 0) + 1

    async def add_message(
        self,
        conversation_id: str,
        *,
        role: str,
        content: str,
        status: str = "completed",
        reasoning_steps: Optional[list] = None,
        tool_calls: Optional[list] = None,
        prompt_tokens: int = 0,
        completion_tokens: int = 0,
        total_tokens: int = 0,
        elapsed_time: int = 0,
        error_message: str = "",
    ) -> AssistantMessage:
        msg = AssistantMessage(
            conversation_id=conversation_id,
            role=role,
            content=content or "",
            status=status,
            reasoning_steps=reasoning_steps or [],
            tool_calls=tool_calls or [],
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=total_tokens,
            elapsed_time=elapsed_time,
            error_message=error_message or "",
            sort=await self._next_message_sort(conversation_id),
        )
        self._db.add(msg)
        await self._db.flush()
        return msg

    async def list_messages(
        self, conversation_id: str, limit: Optional[int] = 500
    ) -> List[AssistantMessage]:
        """按时间正序返回消息。

        若指定 limit，取「最近」limit 条再正序返回，避免长会话只拿到最早一段。
        """
        if limit is None:
            result = await self._db.execute(
                select(AssistantMessage)
                .where(
                    AssistantMessage.conversation_id == conversation_id,
                    AssistantMessage.is_deleted == False,  # noqa: E712
                )
                .order_by(
                    AssistantMessage.sort.asc(),
                    AssistantMessage.sys_create_datetime.asc(),
                )
            )
            return list(result.scalars().all())

        result = await self._db.execute(
            select(AssistantMessage)
            .where(
                AssistantMessage.conversation_id == conversation_id,
                AssistantMessage.is_deleted == False,  # noqa: E712
            )
            .order_by(
                AssistantMessage.sort.desc(),
                AssistantMessage.sys_create_datetime.desc(),
            )
            .limit(limit)
        )
        return list(reversed(result.scalars().all()))

    async def get_history_for_llm(
        self, conversation_id: str, limit: int = 20
    ) -> list[dict]:
        """取最近 N 条消息供 LLM 上下文（按时间正序返回）。"""
        result = await self._db.execute(
            select(AssistantMessage)
            .where(
                AssistantMessage.conversation_id == conversation_id,
                AssistantMessage.is_deleted == False,  # noqa: E712
            )
            .order_by(
                AssistantMessage.sort.desc(),
                AssistantMessage.sys_create_datetime.desc(),
            )
            .limit(limit)
        )
        messages = list(reversed(result.scalars().all()))
        history: list[dict] = []
        for m in messages:
            if m.role not in ("user", "assistant"):
                continue
            if m.status == "failed":
                continue
            history.append({"role": m.role, "content": m.content or ""})
        return history
