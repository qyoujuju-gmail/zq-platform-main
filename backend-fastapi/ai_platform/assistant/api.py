"""
全局助手 HTTP API
"""
from __future__ import annotations

import json
import logging
import asyncio
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from ai_platform.assistant.runtime import AssistantRuntime
from ai_platform.assistant.schemas import (
    AssistantChatInput,
    AssistantConversationCreate,
)
from ai_platform.assistant.session_service import AssistantSessionService
from utils.context import get_current_user_id_from_context

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/assistant", tags=["全局助手"])


def _dt(v) -> Optional[str]:
    if v is None:
        return None
    try:
        return v.isoformat()
    except Exception:  # noqa: BLE001
        return str(v)


@router.get("/bootstrap", summary="全局助手引导配置")
async def assistant_bootstrap(db: AsyncSession = Depends(get_db)):
    runtime = AssistantRuntime(db)
    return await runtime.bootstrap()


@router.post("/chat/stream", summary="全局助手流式对话")
async def assistant_chat_stream(
    data: AssistantChatInput,
    db: AsyncSession = Depends(get_db),
):
    user_id = get_current_user_id_from_context()
    if not user_id:
        raise HTTPException(status_code=401, detail="未登录")

    runtime = AssistantRuntime(db)

    async def generate():
        try:
            async for event in runtime.chat_stream(
                user_id=user_id,
                message=data.message,
                conversation_id=data.conversation_id,
                page_context=data.page_context,
                locale=data.locale or "zh-CN",
            ):
                yield f"data: {json.dumps(event.to_dict(), ensure_ascii=False)}\n\n"
            yield "data: [DONE]\n\n"
        except asyncio.CancelledError:
            # 客户端断开：runtime.finally 已尽量落库，此处静默结束
            raise
        except Exception as exc:  # noqa: BLE001
            logger.exception("assistant chat stream failed")
            err = {"type": "error", "content": str(exc)}
            yield f"data: {json.dumps(err, ensure_ascii=False)}\n\n"
            yield "data: [DONE]\n\n"

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/conversations", summary="会话列表")
async def list_conversations(
    limit: int = Query(50, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    user_id = get_current_user_id_from_context()
    if not user_id:
        raise HTTPException(status_code=401, detail="未登录")
    service = AssistantSessionService(db)
    rows = await service.list_conversations(user_id, limit=limit)
    return [
        {
            "id": c.id,
            "title": c.title or "",
            "agent_id": c.agent_id,
            "model_id": c.model_id,
            "message_count": c.message_count or 0,
            "sys_update_datetime": _dt(c.sys_update_datetime),
        }
        for c in rows
    ]


@router.post("/conversations", summary="新建会话")
async def create_conversation(
    data: AssistantConversationCreate,
    db: AsyncSession = Depends(get_db),
):
    user_id = get_current_user_id_from_context()
    if not user_id:
        raise HTTPException(status_code=401, detail="未登录")
    service = AssistantSessionService(db)
    conv = await service.create_conversation(
        user_id, title=(data.title or "").strip()
    )
    await db.commit()
    return {
        "id": conv.id,
        "title": conv.title or "",
        "agent_id": conv.agent_id,
        "model_id": conv.model_id,
        "message_count": 0,
    }


@router.get("/conversations/{conversation_id}/messages", summary="会话消息")
async def list_messages(
    conversation_id: str,
    db: AsyncSession = Depends(get_db),
):
    user_id = get_current_user_id_from_context()
    if not user_id:
        raise HTTPException(status_code=401, detail="未登录")
    service = AssistantSessionService(db)
    conv = await service.get_conversation(conversation_id, user_id)
    if not conv:
        raise HTTPException(status_code=404, detail="会话不存在")
    rows = await service.list_messages(conversation_id)
    return [
        {
            "id": m.id,
            "role": m.role,
            "content": m.content or "",
            "status": m.status,
            "reasoning_steps": m.reasoning_steps or [],
            "conversation_id": m.conversation_id,
            "sys_create_datetime": _dt(m.sys_create_datetime),
        }
        for m in rows
        if m.role in ("user", "assistant")
    ]


@router.delete("/conversations/{conversation_id}", summary="删除会话")
async def delete_conversation(
    conversation_id: str,
    db: AsyncSession = Depends(get_db),
):
    user_id = get_current_user_id_from_context()
    if not user_id:
        raise HTTPException(status_code=401, detail="未登录")
    service = AssistantSessionService(db)
    ok = await service.soft_delete_conversation(conversation_id, user_id)
    if not ok:
        raise HTTPException(status_code=404, detail="会话不存在")
    await db.commit()
    return {"ok": True}
