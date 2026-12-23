"""全局助手 API Schema"""
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field


class PageContext(BaseModel):
    page_path: Optional[str] = None
    page_title: Optional[str] = None
    menu_name: Optional[str] = None
    application_id: Optional[str] = None
    page_type: Optional[str] = None
    form_code: Optional[str] = None
    form_name: Optional[str] = None
    view_id: Optional[str] = None
    view_type: Optional[str] = None
    view_name: Optional[str] = None
    mode: Optional[str] = None
    record_id: Optional[str] = None
    permissions: Optional[Dict[str, Any]] = None
    path: Optional[str] = None
    title: Optional[str] = None
    appId: Optional[str] = None
    formCode: Optional[str] = None
    viewId: Optional[str] = None
    recordId: Optional[str] = None


class AssistantChatInput(BaseModel):
    message: str = Field(..., min_length=1, description="用户消息")
    conversation_id: Optional[str] = Field(None, description="会话 ID")
    page_context: Optional[Dict[str, Any]] = Field(
        default=None, description="页面上下文"
    )
    locale: Optional[str] = Field(default="zh-CN")


class AssistantConversationCreate(BaseModel):
    title: Optional[str] = ""


class AssistantMessageOut(BaseModel):
    id: str
    role: str
    content: str
    status: str = "completed"
    reasoning_steps: List[Any] = Field(default_factory=list)
    conversation_id: str
    sys_create_datetime: Optional[str] = None


class AssistantConversationOut(BaseModel):
    model_config = ConfigDict(protected_namespaces=())

    id: str
    title: str
    agent_id: str
    model_id: Optional[str] = None
    message_count: int = 0
    sys_update_datetime: Optional[str] = None
