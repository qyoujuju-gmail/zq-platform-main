"""
知识库术语 Schema
"""
from typing import List, Optional

from pydantic import BaseModel, Field, ConfigDict

from app.base_schema import CSTDatetime


class TermCreateInput(BaseModel):
    """创建单条术语"""
    content: str = Field(..., min_length=1, max_length=256, description="术语内容")


class TermBatchCreateInput(BaseModel):
    """批量创建术语"""
    contents: List[str] = Field(..., min_length=1, description="术语内容列表")


class TermUpdateInput(BaseModel):
    """更新术语"""
    content: str = Field(..., min_length=1, max_length=256, description="术语内容")


class TermBatchDeleteInput(BaseModel):
    """批量删除术语"""
    ids: List[str] = Field(..., min_length=1, description="术语 ID 列表")


class TermBatchExportInput(BaseModel):
    """批量导出术语"""
    ids: Optional[List[str]] = Field(None, description="术语 ID 列表，为空则导出全部")


class TermResponse(BaseModel):
    """术语输出"""
    id: str
    knowledge_base_id: str
    content: str
    sys_create_datetime: Optional[CSTDatetime] = None
    sys_update_datetime: Optional[CSTDatetime] = None

    model_config = ConfigDict(from_attributes=True)
