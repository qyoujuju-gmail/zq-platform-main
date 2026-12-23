"""
全局助手 Agent 协议（扩展点）

内置 Platform Copilot 与未来自定义 Agent 均实现此协议。
内置路径禁止依赖 AgentService / WorkflowService。
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, AsyncIterator, Dict, Optional, Protocol, runtime_checkable

from sqlalchemy.ext.asyncio import AsyncSession


@dataclass
class AssistantContext:
    """单次对话请求上下文"""

    user_id: str
    conversation_id: str
    message: str
    model_id: str
    db: AsyncSession
    page_context: Dict[str, Any] = field(default_factory=dict)
    locale: str = "zh-CN"
    system_prompt_override: str = ""
    knowledge_base_ids: list[str] = field(default_factory=list)
    history: list[dict] = field(default_factory=list)
    extras: Dict[str, Any] = field(default_factory=dict)


@dataclass
class AssistantEvent:
    """流式事件（序列化为 SSE data）"""

    type: str
    content: str = ""
    data: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        payload: Dict[str, Any] = {"type": self.type, "content": self.content}
        if self.data:
            payload.update(self.data)
        return payload


@runtime_checkable
class AssistantAgentProtocol(Protocol):
    """可插拔 Agent 协议"""

    id: str
    name: str

    def stream(self, ctx: AssistantContext) -> AsyncIterator[AssistantEvent]:
        """流式执行一轮用户消息"""
        ...
