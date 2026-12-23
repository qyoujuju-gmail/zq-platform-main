"""
Agent 注册表：builtin + 未来 custom 适配器
"""
from __future__ import annotations

from typing import Callable, Dict, List, Optional, Type

from ai_platform.assistant.protocol import AssistantAgentProtocol

AgentFactory = Callable[[], AssistantAgentProtocol]


class AgentRegistry:
    """全局助手 Agent 注册中心"""

    _agents: Dict[str, AgentFactory] = {}

    @classmethod
    def register(cls, agent_id: str, factory: AgentFactory) -> None:
        cls._agents[agent_id] = factory

    @classmethod
    def register_class(cls, agent_cls: Type[AssistantAgentProtocol]) -> Type[AssistantAgentProtocol]:
        instance_id = getattr(agent_cls, "id", None) or agent_cls.__name__
        cls.register(instance_id, agent_cls)
        return agent_cls

    @classmethod
    def get(cls, agent_id: str) -> Optional[AssistantAgentProtocol]:
        factory = cls._agents.get(agent_id)
        if not factory:
            return None
        return factory()

    @classmethod
    def list_ids(cls) -> List[str]:
        return list(cls._agents.keys())

    @classmethod
    def ensure_defaults(cls) -> None:
        """延迟注册内置 Agent，避免循环导入"""
        if "builtin.platform" in cls._agents:
            return
        from ai_platform.assistant.builtin.platform_agent import BuiltinPlatformAgent

        cls.register("builtin.platform", BuiltinPlatformAgent)
