"""工具基类"""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Dict

from ai_platform.assistant.protocol import AssistantContext


class BaseAssistantTool(ABC):
    name: str = ""
    description: str = ""
    parameters: Dict[str, Any] = {
        "type": "object",
        "properties": {},
        "required": [],
    }

    def to_llm_tool(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "description": self.description,
            "parameters": self.parameters,
        }

    @abstractmethod
    async def execute(
        self, args: Dict[str, Any], ctx: AssistantContext
    ) -> Dict[str, Any]:
        ...
