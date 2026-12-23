"""ZQ Platform MCP 模块：对外 Server + 预留 Client 协议。"""

from ai_platform.mcp.api import router as mcp_admin_router

__all__ = ["mcp_admin_router"]
