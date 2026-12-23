"""MCP 管理 API Schema。"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field

from app.base_schema import CSTDatetime


class McpSettingsUpdate(BaseModel):
    enabled: Optional[bool] = None
    allow_write: Optional[bool] = None
    allow_design: Optional[bool] = None
    allow_schema_write: Optional[bool] = None
    enabled_tool_names: Optional[List[str]] = None
    rate_limit_per_minute: Optional[int] = Field(None, ge=1, le=600)


class McpSettingsOut(BaseModel):
    enabled: bool
    allow_write: bool
    allow_design: bool = False
    allow_schema_write: bool = False
    enabled_tool_names: Optional[List[str]] = None
    rate_limit_per_minute: int = 60


class McpToolOut(BaseModel):
    name: str
    description: str
    risk: str
    source: str = "platform"
    parameters: Dict[str, Any] = Field(default_factory=dict)


class McpCallLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: Optional[str] = None
    username: str = ""
    tool_name: str
    risk: str = "read"
    ok: bool = True
    latency_ms: int = 0
    error_code: str = ""
    argument_summary: Dict[str, Any] = Field(default_factory=dict)
    source: str = "platform"
    server_code: str = ""
    agent_id: Optional[str] = None
    sys_create_datetime: Optional[CSTDatetime] = None


class McpServerCreate(BaseModel):
    name: str = Field(..., max_length=100)
    code: str = Field(..., max_length=100)
    transport: str = Field(default="http", max_length=20)
    endpoint_url: str = Field(default="", max_length=500)
    auth_type: str = Field(default="bearer", max_length=20)
    auth_config: Dict[str, Any] = Field(default_factory=dict)
    status: str = Field(default="disabled", max_length=20)
    description: str = Field(default="")
    enabled_tool_names: Optional[List[str]] = None
    allow_write: bool = False


class McpServerUpdate(BaseModel):
    name: Optional[str] = Field(None, max_length=100)
    transport: Optional[str] = Field(None, max_length=20)
    endpoint_url: Optional[str] = Field(None, max_length=500)
    auth_type: Optional[str] = Field(None, max_length=20)
    auth_config: Optional[Dict[str, Any]] = None
    status: Optional[str] = Field(None, max_length=20)
    description: Optional[str] = None
    enabled_tool_names: Optional[List[str]] = None
    allow_write: Optional[bool] = None


class McpServerOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    code: str
    transport: str = "http"
    endpoint_url: str = ""
    auth_type: str = "bearer"
    auth_config: Dict[str, Any] = Field(default_factory=dict)
    status: str = "disabled"
    description: str = ""
    enabled_tool_names: Optional[List[str]] = None
    allow_write: bool = False
    last_test_at: Optional[CSTDatetime] = None
    last_test_ok: Optional[bool] = None
    last_test_message: str = ""
    tool_count: int = 0
    sys_create_datetime: Optional[CSTDatetime] = None


class McpRemoteToolPreview(BaseModel):
    name: str
    full_name: str = ""
    description: str = ""
    risk: str = "read"
    enabled: bool = True
    parameters: Dict[str, Any] = Field(default_factory=dict)


class McpServerTestOut(BaseModel):
    ok: bool
    protocol_version: str = ""
    tool_count: int = 0
    tools_preview: List[McpRemoteToolPreview] = Field(default_factory=list)
    message: str = ""
