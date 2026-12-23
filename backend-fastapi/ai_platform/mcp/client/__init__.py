"""外部 MCP Client：连接、会话、工具缓存。"""

from ai_platform.mcp.client.session import (
    call_remote_tool,
    list_remote_tools,
    test_remote_connection,
)

__all__ = [
    "call_remote_tool",
    "list_remote_tools",
    "test_remote_connection",
]
