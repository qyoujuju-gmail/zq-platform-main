"""
知识库文档 Schema
"""
from typing import Optional, List, Literal, Dict, Any
from datetime import datetime

from pydantic import BaseModel, Field, ConfigDict, model_validator

from app.base_schema import CSTDatetime


class DocumentUploadInput(BaseModel):
    """文档上传输入（通过文件管理系统上传后传入 file_id）"""
    file_id: str = Field(..., description="文件ID（来自文件管理系统）")
    name: Optional[str] = Field(None, description="文档名称（不传则使用文件名）")
    source_type: str = Field(default="file", description="来源类型: file/qa/table")
    patterns: Optional[List[str]] = Field(None, description="分段正则（preset key 或正则字符串）")
    with_filter: bool = Field(default=False, description="自动清洗特殊字符")
    paragraph_size: Optional[int] = Field(None, description="逻辑段大小")


class DocumentWebImportInput(BaseModel):
    """Web 站点导入"""
    url: str = Field(..., description="站点 URL")
    selector: str = Field(default="", description="CSS 选择器")
    follow_links: bool = Field(default=True, description="是否跟随子链接")
    name: Optional[str] = Field(None, description="文档名称")


class DocumentWebSyncInput(BaseModel):
    """Web 文档同步"""
    document_id: Optional[str] = Field(None, description="文档ID（不传则按 URL 匹配）")
    url: Optional[str] = Field(None, description="站点 URL")


class DocumentBatchUploadInput(BaseModel):
    """批量文档上传"""
    file_ids: List[str] = Field(..., min_length=1, description="文件ID列表")


class BatchCreateIndexOptions(BaseModel):
    """确认入库时的索引配置快照"""
    chunk_strategy: str = "recursive"
    chunk_size: int = 500
    chunk_overlap: int = 50
    paragraph_size: int = 4096
    patterns: Optional[List[str]] = None
    with_filter: bool = False
    process_rules: Optional[Dict[str, Any]] = None


class BatchCreateParagraphInput(BaseModel):
    """确认入库 - 逻辑段"""
    title: Optional[str] = ""
    content: str = Field(..., min_length=1)
    problem_list: Optional[List[str]] = None


class BatchCreateSegmentInput(BaseModel):
    """确认入库 - 检索块"""
    content: str = Field(..., min_length=1)
    answer: Optional[str] = None
    paragraph_title: Optional[str] = None
    paragraph_position: Optional[int] = None
    metadata: Optional[Dict[str, Any]] = None


class BatchCreateDocumentInput(BaseModel):
    """确认入库 - 单文档"""
    name: str = Field(..., min_length=1, max_length=255)
    source_file_id: Optional[str] = None
    source_type: str = Field(default="file", description="来源类型: file/qa/table")
    mode: Literal["segments", "paragraphs"] = "segments"
    segments: Optional[List[BatchCreateSegmentInput]] = None
    paragraphs: Optional[List[BatchCreateParagraphInput]] = None
    index_options: Optional[BatchCreateIndexOptions] = None

    @model_validator(mode='after')
    def validate_mode_payload(self):
        if self.mode == 'segments' and not self.segments:
            raise ValueError('mode=segments 时必须提供 segments')
        if self.mode == 'paragraphs' and not self.paragraphs:
            raise ValueError('mode=paragraphs 时必须提供 paragraphs')
        return self


class BatchCreateInput(BaseModel):
    """批量确认入库"""
    documents: List[BatchCreateDocumentInput] = Field(..., min_length=1)


class DocumentResponse(BaseModel):
    """文档输出"""
    id: str
    knowledge_base_id: str
    file_id: Optional[str] = None
    name: str
    file_type: str = ""
    source_type: str = "file"
    source_meta: Optional[dict] = None
    file_size: int = 0
    content_hash: str = ""
    segment_count: int = 0
    paragraph_count: int = 0
    token_count: int = 0
    char_count: int = 0
    status: str = "pending"
    error_message: str = ""
    duplicate_warning: Optional[str] = None
    enabled: bool = True
    indexing_started_at: Optional[CSTDatetime] = None
    indexing_completed_at: Optional[CSTDatetime] = None
    sys_create_datetime: Optional[CSTDatetime] = None
    sys_update_datetime: Optional[CSTDatetime] = None

    model_config = ConfigDict(from_attributes=True)


class DocumentListResponse(BaseModel):
    """文档列表输出"""
    id: str
    knowledge_base_id: str
    file_id: Optional[str] = None
    name: str
    file_type: str = ""
    source_type: str = "file"
    source_meta: Optional[dict] = None
    file_size: int = 0
    segment_count: int = 0
    paragraph_count: int = 0
    token_count: int = 0
    status: str = "pending"
    duplicate_warning: Optional[str] = None
    enabled: bool = True
    sys_create_datetime: Optional[CSTDatetime] = None

    model_config = ConfigDict(from_attributes=True)
