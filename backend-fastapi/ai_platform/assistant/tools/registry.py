"""工具注册表"""
from __future__ import annotations

from typing import Dict, List, Optional

from ai_platform.assistant.tools.base import BaseAssistantTool


class ToolRegistry:
    _tools: Dict[str, BaseAssistantTool] = {}
    _builtins_ensured: bool = False

    @classmethod
    def register(cls, tool: BaseAssistantTool) -> None:
        cls._tools[tool.name] = tool

    @classmethod
    def get(cls, name: str) -> Optional[BaseAssistantTool]:
        cls.ensure_builtins()
        return cls._tools.get(name)

    @classmethod
    def list_tools(cls) -> List[BaseAssistantTool]:
        cls.ensure_builtins()
        return list(cls._tools.values())

    @classmethod
    def list_llm_tools(cls) -> List[dict]:
        return [t.to_llm_tool() for t in cls.list_tools()]

    @classmethod
    def ensure_builtins(cls) -> None:
        """按 name 幂等补齐内置工具，避免热重载后缺工具。"""
        from ai_platform.assistant.tools.builtin.describe_page import DescribePageTool
        from ai_platform.assistant.tools.builtin.get_current_user import (
            GetCurrentUserTool,
        )
        from ai_platform.assistant.tools.builtin.get_form_runtime_meta import (
            GetFormRuntimeMetaTool,
        )
        from ai_platform.assistant.tools.builtin.open_form_add import OpenFormAddTool
        from ai_platform.assistant.tools.builtin.open_page import OpenPageTool
        from ai_platform.assistant.tools.builtin.propose_form_fill import (
            ProposeFormFillTool,
        )
        from ai_platform.assistant.tools.builtin.propose_list_filters import (
            ProposeListFiltersTool,
        )
        from ai_platform.assistant.tools.builtin.search_knowledge import (
            SearchKnowledgeTool,
        )
        from ai_platform.assistant.tools.builtin.search_menus import SearchMenusTool

        builtins = (
            GetCurrentUserTool(),
            SearchMenusTool(),
            DescribePageTool(),
            SearchKnowledgeTool(),
            GetFormRuntimeMetaTool(),
            ProposeListFiltersTool(),
            ProposeFormFillTool(),
            OpenFormAddTool(),
            OpenPageTool(),
        )
        for tool in builtins:
            if tool.name not in cls._tools:
                cls.register(tool)
        cls._builtins_ensured = True
