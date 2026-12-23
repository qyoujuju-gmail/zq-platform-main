"""
知识库术语表模型

用于改善中文分词与关键词检索，对齐  Termbase 设计。
"""
from sqlalchemy import Column, String, Index

from app.base_model import BaseModel


class KnowledgeTerm(BaseModel):
    """知识库术语（自定义分词词典）"""
    __tablename__ = "ai_knowledge_term"

    knowledge_base_id = Column(
        String(21),
        nullable=False,
        index=True,
        comment="所属知识库ID（逻辑外键关联 ai_knowledge_base）",
    )
    content = Column(String(256), nullable=False, comment="术语内容")

    __table_args__ = (
        Index('idx_knowledge_term_kb_content', 'knowledge_base_id', 'content'),
    )
