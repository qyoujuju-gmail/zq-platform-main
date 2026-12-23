"""
全局助手模块

独立于智能体/工作流；通过 AssistantAgentProtocol 扩展自定义 Agent。
"""
from ai_platform.assistant.api import router as assistant_router
from ai_platform.assistant.registry import AgentRegistry

__all__ = ["assistant_router", "AgentRegistry"]
