"""
全局助手运行时：选 Agent、管会话、统一流式事件
"""
from __future__ import annotations

import asyncio
import logging
from typing import Any, AsyncIterator, Dict, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ai_platform.assistant.config import DEFAULT_AGENT_ID, get_assistant_config
from ai_platform.assistant.protocol import AssistantContext, AssistantEvent
from ai_platform.assistant.registry import AgentRegistry
from ai_platform.assistant.session_service import AssistantSessionService
from ai_platform.models.model import LLMModel
from ai_platform.utils.llm_errors import llm_error_to_user_message

logger = logging.getLogger(__name__)


class AssistantRuntime:
    def __init__(self, db: AsyncSession):
        self._db = db
        self._sessions = AssistantSessionService(db)

    async def resolve_model_id(self, configured: str = "") -> Optional[str]:
        if configured:
            result = await self._db.execute(
                select(LLMModel).where(
                    LLMModel.id == configured,
                    LLMModel.is_active == True,  # noqa: E712
                    LLMModel.is_deleted == False,  # noqa: E712
                )
            )
            if result.scalar_one_or_none():
                return configured

        # 优先选择支持 function call 的 chat 模型（助手依赖工具调用）
        result = await self._db.execute(
            select(LLMModel)
            .where(
                LLMModel.is_active == True,  # noqa: E712
                LLMModel.is_deleted == False,  # noqa: E712
                LLMModel.model_type == "chat",
                LLMModel.supports_function_call == True,  # noqa: E712
            )
            .order_by(LLMModel.sort.asc(), LLMModel.sys_create_datetime.asc())
            .limit(1)
        )
        model = result.scalar_one_or_none()
        if model:
            return model.id

        result = await self._db.execute(
            select(LLMModel)
            .where(
                LLMModel.is_active == True,  # noqa: E712
                LLMModel.is_deleted == False,  # noqa: E712
                LLMModel.model_type == "chat",
            )
            .order_by(LLMModel.sort.asc(), LLMModel.sys_create_datetime.asc())
            .limit(1)
        )
        model = result.scalar_one_or_none()
        return model.id if model else None

    async def bootstrap(self) -> Dict[str, Any]:
        AgentRegistry.ensure_defaults()
        cfg = await get_assistant_config()
        if not cfg["enabled"]:
            return {"enabled": False, "reason": "disabled"}

        model_id = await self.resolve_model_id(cfg["model_id"])
        if not model_id:
            return {"enabled": False, "reason": "no_model"}

        agent = AgentRegistry.get(cfg["agent_id"]) or AgentRegistry.get(
            DEFAULT_AGENT_ID
        )
        if not agent:
            return {"enabled": False, "reason": "no_agent"}

        return {
            "enabled": True,
            "agent": {
                "id": agent.id,
                "name": agent.name,
                "code": agent.id,
                "description": "跨页面可用的平台级 AI 助手",
                "welcome": "你好，我是平台助手。可以问我功能入口、当前页面说明或知识库问题。",
            },
            "model_id": model_id,
            "agent_id": cfg["agent_id"],
            "knowledge_base_ids": cfg["knowledge_base_ids"],
        }

    async def _persist_assistant_turn(
        self,
        *,
        conv,
        message: str,
        model_id: str,
        assistant_content: str,
        reasoning_steps: list,
        tokens_used: int,
        elapsed: int,
        errored: bool,
        error_text: str = "",
        cancelled: bool = False,
    ) -> None:
        """落库助手回复并更新会话计数（可在 message_end 前或取消时调用）。"""
        if cancelled and not errored:
            status = "failed"
            content = assistant_content or "对话已取消"
            err = "cancelled"
        elif errored:
            status = "failed"
            content = assistant_content or error_text or "对话失败"
            err = error_text or "error"
        else:
            status = "completed"
            content = assistant_content
            err = ""

        await self._sessions.add_message(
            conv.id,
            role="assistant",
            content=content,
            status=status,
            error_message=err,
            reasoning_steps=reasoning_steps,
            total_tokens=tokens_used if status == "completed" else 0,
            elapsed_time=elapsed if status == "completed" else 0,
        )
        conv.message_count = (conv.message_count or 0) + 2
        if status == "completed":
            conv.total_tokens = (conv.total_tokens or 0) + tokens_used
        if not conv.title:
            conv.title = (message or "")[:40] or "新对话"
        conv.model_id = model_id
        await self._db.commit()

    async def chat_stream(
        self,
        *,
        user_id: str,
        message: str,
        conversation_id: Optional[str] = None,
        page_context: Optional[Dict[str, Any]] = None,
        locale: str = "zh-CN",
    ) -> AsyncIterator[AssistantEvent]:
        AgentRegistry.ensure_defaults()
        cfg = await get_assistant_config()
        if not cfg["enabled"]:
            yield AssistantEvent(type="error", content="全局助手未启用")
            return

        model_id = await self.resolve_model_id(cfg["model_id"])
        if not model_id:
            yield AssistantEvent(type="error", content="未配置可用的对话模型")
            return

        agent = AgentRegistry.get(cfg["agent_id"]) or AgentRegistry.get(
            DEFAULT_AGENT_ID
        )
        if not agent:
            yield AssistantEvent(type="error", content="助手 Agent 未注册")
            return

        conv = None
        if conversation_id:
            conv = await self._sessions.get_conversation(conversation_id, user_id)
            if not conv:
                yield AssistantEvent(
                    type="error",
                    content="会话不存在或无权访问",
                    data={"error": "conversation_not_found"},
                )
                return
        if not conv:
            conv = await self._sessions.create_conversation(
                user_id,
                agent_id=agent.id,
                model_id=model_id,
            )
            await self._db.commit()

        history = await self._sessions.get_history_for_llm(conv.id, limit=20)
        await self._sessions.add_message(
            conv.id, role="user", content=message, status="completed"
        )
        await self._db.commit()

        ctx = AssistantContext(
            user_id=user_id,
            conversation_id=conv.id,
            message=message,
            model_id=model_id,
            db=self._db,
            page_context=page_context or {},
            locale=locale,
            system_prompt_override=cfg.get("system_prompt") or "",
            knowledge_base_ids=cfg.get("knowledge_base_ids") or [],
            history=history,
        )

        assistant_content = ""
        reasoning_steps: list = []
        tokens_used = 0
        elapsed = 0
        errored = False
        error_text = ""
        persisted = False
        cancelled = False

        try:
            async for event in agent.stream(ctx):
                if event.type == "delta":
                    assistant_content += event.content or ""
                elif event.type == "tool_result":
                    # 取消/出错时 finally 仍能带上已执行工具轨迹
                    step = {
                        "type": "tool_call",
                        "content": event.content or event.data.get("tool") or "tool",
                        "tool": event.data.get("tool") or event.content,
                        "params": event.data.get("arguments"),
                        "arguments": event.data.get("arguments"),
                        "result": event.data.get("result"),
                        "status": "completed",
                    }
                    reasoning_steps.append(step)
                elif event.type == "message_end":
                    # 以 agent 最终 content 为准，避免工具轮中间 delta 污染落库
                    assistant_content = event.content or ""
                    tokens_used = int(event.data.get("tokens_used") or 0)
                    elapsed = int(event.data.get("elapsed_time") or 0)
                    end_steps = event.data.get("reasoning_steps")
                    if isinstance(end_steps, list) and end_steps:
                        reasoning_steps = end_steps
                    # 先落库再推送给前端，避免客户端收到完成态但库中无记录
                    try:
                        await self._persist_assistant_turn(
                            conv=conv,
                            message=message,
                            model_id=model_id,
                            assistant_content=assistant_content,
                            reasoning_steps=reasoning_steps,
                            tokens_used=tokens_used,
                            elapsed=elapsed,
                            errored=False,
                        )
                        persisted = True
                    except Exception as exc:  # noqa: BLE001
                        logger.exception("persist assistant message failed")
                        try:
                            await self._db.rollback()
                        except Exception:  # noqa: BLE001
                            pass
                        try:
                            await self._persist_assistant_turn(
                                conv=conv,
                                message=message,
                                model_id=model_id,
                                assistant_content=assistant_content,
                                reasoning_steps=reasoning_steps,
                                tokens_used=0,
                                elapsed=0,
                                errored=True,
                                error_text=f"保存回复失败: {exc}",
                            )
                            persisted = True
                        except Exception:  # noqa: BLE001
                            logger.exception("persist failed assistant fallback failed")
                            try:
                                await self._db.rollback()
                            except Exception:  # noqa: BLE001
                                pass
                        yield AssistantEvent(
                            type="error",
                            content=f"保存回复失败: {exc}",
                            data={
                                "conversation_id": conv.id,
                                "error": "persist_failed",
                            },
                        )
                        return
                elif event.type == "error":
                    errored = True
                    error_text = (
                        event.content
                        or str(event.data.get("error") or "")
                        or "对话失败"
                    )
                if "conversation_id" not in event.data:
                    event.data["conversation_id"] = conv.id
                yield event
        except asyncio.CancelledError:
            cancelled = True
            # persist 已成功则勿在 finally 再写 cancelled 副本
            raise
        except Exception as exc:  # noqa: BLE001
            logger.exception("assistant stream failed")
            errored = True
            error_text = llm_error_to_user_message(exc)
            yield AssistantEvent(
                type="error",
                content=error_text,
                data={"conversation_id": conv.id, "error": error_text},
            )
        finally:
            if not persisted:
                try:
                    await self._persist_assistant_turn(
                        conv=conv,
                        message=message,
                        model_id=model_id,
                        assistant_content=assistant_content,
                        reasoning_steps=reasoning_steps,
                        tokens_used=tokens_used,
                        elapsed=elapsed,
                        errored=errored or cancelled,
                        error_text=error_text,
                        cancelled=cancelled and not errored,
                    )
                    persisted = True
                except Exception:  # noqa: BLE001
                    logger.exception("persist assistant turn in finally failed")
                    try:
                        await self._db.rollback()
                    except Exception:  # noqa: BLE001
                        pass
