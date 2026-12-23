"""
知识库段落模型（逻辑段 / Paragraph）

文档经过第一层分块后的逻辑单元，用于检索时提供完整上下文。
检索块（Segment）通过 paragraph_id 关联到段落。
"""
from sqlalchemy import Column, String, Text, Integer, Boolean, JSON, Index

from app.base_model import BaseModel


class KnowledgeParagraph(BaseModel):
    """
    知识库段落（逻辑段）

    对应  的 Paragraph 层：管理/展示/LLM 上下文使用完整段落内容，
    向量与全文检索在更小的 Segment 层进行。
    """
    __tablename__ = "ai_knowledge_paragraph"

    knowledge_base_id = Column(String(21), nullable=False, index=True, comment="所属知识库ID")
    document_id = Column(String(21), nullable=False, index=True, comment="所属文档ID")

    position = Column(Integer, default=0, comment="在文档中的位置序号")
    title = Column(String(512), nullable=True, comment="段落标题（Markdown 标题等）")
    content = Column(Text, nullable=False, comment="段落完整文本内容")
    token_count = Column(Integer, default=0, comment="Token 数")
    char_count = Column(Integer, default=0, comment="字符数")
    word_count = Column(Integer, default=0, comment="词数")
    segment_count = Column(Integer, default=0, comment="下属检索块数量")

    page_number = Column(Integer, nullable=True, comment="来源页码（PDF/PPT）")
    extra_metadata = Column(JSON, nullable=True, comment="元数据（标题层级/来源等）")

    enabled = Column(Boolean, default=True, comment="是否启用")

    __table_args__ = (
        Index('idx_paragraph_kb_doc', 'knowledge_base_id', 'document_id'),
        Index('idx_paragraph_kb_enabled', 'knowledge_base_id', 'enabled'),
    )
