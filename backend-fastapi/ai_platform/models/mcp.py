"""
MCP 相关数据模型
"""
from sqlalchemy import Column, String, Text, Integer, Boolean, JSON, DateTime

from app.base_model import BaseModel


class McpEndpoint(BaseModel):
    """平台 MCP Server 开关与暴露范围（通常仅一行）"""

    __tablename__ = "ai_mcp_endpoint"

    enabled = Column(Boolean, default=False, comment="是否对外提供 MCP Server")
    allow_write = Column(Boolean, default=False, comment="是否允许运行态写工具")
    allow_design = Column(
        Boolean, default=False, comment="是否允许设计预览工具（risk=design）"
    )
    allow_schema_write = Column(
        Boolean, default=False, comment="是否允许设计落库工具（risk=schema）"
    )
    enabled_tool_names = Column(
        JSON,
        default=None,
        comment="启用的工具名列表：NULL=全部已注册工具，[]=不暴露，[...] =指定工具",
    )
    rate_limit_per_minute = Column(
        Integer, default=60, comment="每用户每分钟调用上限"
    )


class McpCallLog(BaseModel):
    """MCP 工具调用审计（参数仅存脱敏摘要）"""

    __tablename__ = "ai_mcp_call_log"

    user_id = Column(String(21), nullable=True, index=True, comment="调用用户ID")
    tool_name = Column(String(100), nullable=False, index=True, comment="工具名")
    risk = Column(String(20), default="read", comment="read/write/design/schema")
    ok = Column(Boolean, default=True, comment="是否成功")
    latency_ms = Column(Integer, default=0, comment="耗时毫秒")
    error_code = Column(String(100), default="", comment="错误码")
    argument_summary = Column(JSON, default=dict, comment="脱敏参数摘要")
    source = Column(
        String(20), default="platform", comment="platform/remote/agent"
    )
    server_code = Column(String(100), default="", comment="远端 MCP 编码")
    agent_id = Column(String(21), nullable=True, index=True, comment="智能体ID")


class McpServer(BaseModel):
    """外部 MCP Server 连接配置（平台作为 Client 消费）"""

    __tablename__ = "ai_mcp_server"

    name = Column(String(100), nullable=False, comment="显示名称")
    code = Column(String(100), unique=True, nullable=False, comment="唯一编码")
    transport = Column(String(20), default="http", comment="传输: http")
    endpoint_url = Column(String(500), default="", comment="MCP Server URL")
    auth_type = Column(String(20), default="bearer", comment="none/bearer")
    auth_config = Column(JSON, default=dict, comment="鉴权配置（密钥不回显）")
    status = Column(String(20), default="disabled", comment="disabled/enabled")
    description = Column(Text, default="", comment="描述")
    enabled_tool_names = Column(
        JSON,
        nullable=True,
        comment="NULL=全部, []=无, [...]=白名单",
    )
    allow_write = Column(
        Boolean, default=False, comment="是否允许远端 write 类工具"
    )
    last_test_at = Column(DateTime, nullable=True, comment="最近测试时间")
    last_test_ok = Column(Boolean, nullable=True, comment="最近测试是否成功")
    last_test_message = Column(String(500), default="", comment="最近测试消息")
    tool_count = Column(
        Integer, default=0, comment="最近一次 test 拉到的工具数"
    )
