"""
全局助手会话模型（独立于 ai_agent_*）
"""
from sqlalchemy import Column, String, Text, Integer, JSON, Index

from app.base_model import BaseModel


class AssistantConversation(BaseModel):
    """全局助手对话"""

    __tablename__ = "ai_assistant_conversation"

    user_id = Column(String(21), nullable=False, index=True, comment="用户ID")
    title = Column(String(200), default="", comment="对话标题")
    agent_id = Column(String(100), default="builtin.platform", comment="Agent 实现 ID")
    model_id = Column(String(21), nullable=True, comment="使用的模型ID")
    extra_data = Column(JSON, default=dict, comment="元数据")
    message_count = Column(Integer, default=0, comment="消息数量")
    total_tokens = Column(Integer, default=0, comment="总 Token")

    __table_args__ = (
        Index("ix_ai_assistant_conversation_user", "user_id"),
    )


class AssistantMessage(BaseModel):
    """全局助手消息"""

    __tablename__ = "ai_assistant_message"

    conversation_id = Column(
        String(21), nullable=False, index=True, comment="对话ID"
    )
    role = Column(String(20), nullable=False, comment="角色: user/assistant/tool/system")
    content = Column(Text, default="", comment="消息内容")
    status = Column(String(20), default="completed", comment="状态")
    reasoning_steps = Column(JSON, default=list, comment="推理/工具步骤")
    tool_calls = Column(JSON, default=list, comment="工具调用记录")
    prompt_tokens = Column(Integer, default=0, comment="提示 Token")
    completion_tokens = Column(Integer, default=0, comment="生成 Token")
    total_tokens = Column(Integer, default=0, comment="总 Token")
    elapsed_time = Column(Integer, default=0, comment="耗时毫秒")
    error_message = Column(Text, default="", comment="错误信息")

    __table_args__ = (
        Index(
            "ix_ai_assistant_message_conversation_role",
            "conversation_id",
            "role",
        ),
    )
