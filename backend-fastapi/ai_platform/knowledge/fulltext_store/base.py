"""
全文检索存储抽象基类

定义全文检索后端的统一接口，与业务数据库解耦。
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class SegmentFulltextDocument:
    """分段全文索引文档"""
    segment_id: str
    knowledge_base_id: str
    document_id: str
    content: str
    answer: Optional[str] = None
    keywords: Optional[List[str]] = None
    enabled: bool = True
    embedding_status: str = "pending"
    position: int = 0
    extra_metadata: Optional[Dict[str, Any]] = None


@dataclass
class AnnotationFulltextDocument:
    """标注全文索引文档"""
    annotation_id: str
    knowledge_base_id: str
    question: str
    answer: str
    enabled: bool = True


@dataclass
class FulltextSearchHit:
    """全文检索命中结果"""
    id: str
    score: float
    payload: Dict[str, Any] = field(default_factory=dict)


@dataclass
class AdminSearchResult:
    """管理端分页搜索结果"""
    ids: List[str]
    total: int


class BaseFulltextStore(ABC):
    """全文检索存储抽象基类"""

    @staticmethod
    def segments_index_name(prefix: str) -> str:
        return f"{prefix}_segments"

    @staticmethod
    def annotations_index_name(prefix: str) -> str:
        return f"{prefix}_annotations"

    @abstractmethod
    async def ensure_indices(self) -> None:
        """确保索引存在"""
        ...

    @abstractmethod
    async def upsert_segments(self, docs: List[SegmentFulltextDocument]) -> None:
        """批量写入/更新分段"""
        ...

    @abstractmethod
    async def upsert_annotations(self, docs: List[AnnotationFulltextDocument]) -> None:
        """批量写入/更新标注"""
        ...

    @abstractmethod
    async def delete_segments(self, segment_ids: List[str]) -> None:
        """批量删除分段"""
        ...

    @abstractmethod
    async def delete_annotations(self, annotation_ids: List[str]) -> None:
        """批量删除标注"""
        ...

    @abstractmethod
    async def delete_by_document(self, knowledge_base_id: str, document_id: str) -> None:
        """按文档删除分段"""
        ...

    @abstractmethod
    async def delete_by_knowledge_base(self, knowledge_base_id: str) -> None:
        """按知识库删除分段与标注"""
        ...

    @abstractmethod
    async def update_segments_enabled_by_document(
        self,
        knowledge_base_id: str,
        document_id: str,
        enabled: bool,
    ) -> None:
        """按文档批量更新分段 enabled 状态"""
        ...

    @abstractmethod
    async def search_segments(
        self,
        query: str,
        knowledge_base_ids: List[str],
        top_k: int = 10,
        metadata_filter: Optional[Dict[str, Any]] = None,
        enabled: bool = True,
    ) -> List[FulltextSearchHit]:
        """RAG 全文检索"""
        ...

    @abstractmethod
    async def search_segments_admin(
        self,
        knowledge_base_id: str,
        keyword: str,
        page: int = 1,
        page_size: int = 20,
        enabled: Optional[bool] = None,
        embedding_status: Optional[str] = None,
        metadata_key: Optional[str] = None,
        metadata_value: Optional[str] = None,
        document_id: Optional[str] = None,
    ) -> AdminSearchResult:
        """管理端分段关键词搜索"""
        ...

    @abstractmethod
    async def search_annotations_admin(
        self,
        knowledge_base_id: str,
        keyword: str,
        page: int = 1,
        page_size: int = 20,
    ) -> AdminSearchResult:
        """管理端标注关键词搜索"""
        ...

    @abstractmethod
    async def health_check(self) -> bool:
        """健康检查"""
        ...
