"""
Elasticsearch 全文检索实现
"""
import logging
from typing import Any, Dict, List, Optional

from elasticsearch import AsyncElasticsearch
from elasticsearch.exceptions import ApiError, NotFoundError
from elasticsearch.helpers import async_bulk

from ai_platform.knowledge.fulltext_store.base import (
    AdminSearchResult,
    AnnotationFulltextDocument,
    BaseFulltextStore,
    FulltextSearchHit,
    SegmentFulltextDocument,
)
from ai_platform.knowledge.fulltext_store.query_builder import (
    build_annotation_admin_search_query,
    build_segment_admin_search_query,
    build_segment_search_query,
    normalize_scores,
)

logger = logging.getLogger(__name__)


def _is_not_found_error(exc: Exception) -> bool:
    if isinstance(exc, NotFoundError):
        return True
    return isinstance(exc, ApiError) and getattr(getattr(exc, "meta", None), "status", None) == 404


def _is_ik_missing_error(exc: Exception) -> bool:
    message = str(exc).lower()
    return "ik_max_word" in message or "ik_smart" in message or "ik_index" in message


def _build_index_settings(use_ik: bool) -> Dict[str, Any]:
    if not use_ik:
        return {}
    return {
        "analysis": {
            "analyzer": {
                "ik_index": {
                    "type": "custom",
                    "tokenizer": "ik_max_word",
                },
                "ik_search": {
                    "type": "custom",
                    "tokenizer": "ik_smart",
                },
            }
        }
    }


def _text_field_mapping(use_ik: bool) -> Dict[str, Any]:
    if use_ik:
        return {"type": "text", "analyzer": "ik_index", "search_analyzer": "ik_search"}
    return {"type": "text"}


def build_segments_index_mappings(use_ik: bool) -> Dict[str, Any]:
    text_field = _text_field_mapping(use_ik)
    return {
        "properties": {
            "segment_id": {"type": "keyword"},
            "knowledge_base_id": {"type": "keyword"},
            "document_id": {"type": "keyword"},
            "content": text_field,
            "answer": text_field,
            "keywords": {"type": "keyword"},
            "enabled": {"type": "boolean"},
            "embedding_status": {"type": "keyword"},
            "position": {"type": "integer"},
            "extra_metadata": {"type": "flattened"},
        }
    }


def build_annotations_index_mappings(use_ik: bool) -> Dict[str, Any]:
    text_field = _text_field_mapping(use_ik)
    return {
        "properties": {
            "annotation_id": {"type": "keyword"},
            "knowledge_base_id": {"type": "keyword"},
            "question": text_field,
            "answer": text_field,
            "enabled": {"type": "boolean"},
        }
    }


# 兼容旧引用
SEGMENTS_INDEX_SETTINGS = _build_index_settings(True)
SEGMENTS_INDEX_MAPPINGS = build_segments_index_mappings(True)
ANNOTATIONS_INDEX_SETTINGS = SEGMENTS_INDEX_SETTINGS
ANNOTATIONS_INDEX_MAPPINGS = build_annotations_index_mappings(True)


class ElasticsearchFulltextStore(BaseFulltextStore):
    """Elasticsearch 全文检索存储"""

    def __init__(
        self,
        host: str = "localhost",
        port: int = 9200,
        username: Optional[str] = None,
        password: Optional[str] = None,
        index_prefix: str = "zq_knowledge",
        use_ssl: bool = False,
    ):
        self._host = host
        self._port = port
        self._username = username
        self._password = password
        self._index_prefix = index_prefix
        self._use_ssl = use_ssl
        self._client: Optional[AsyncElasticsearch] = None
        self._ik_available: Optional[bool] = None

    @property
    def segments_index(self) -> str:
        return self.segments_index_name(self._index_prefix)

    @property
    def annotations_index(self) -> str:
        return self.annotations_index_name(self._index_prefix)

    async def _get_client(self) -> AsyncElasticsearch:
        if self._client is None:
            if self._host.startswith("http://") or self._host.startswith("https://"):
                hosts = [self._host]
            else:
                scheme = "https" if self._use_ssl else "http"
                hosts = [f"{scheme}://{self._host}:{self._port}"]
            auth = None
            if self._username and self._password:
                auth = (self._username, self._password)
            self._client = AsyncElasticsearch(
                hosts=hosts,
                basic_auth=auth,
                verify_certs=False,
                request_timeout=30,
            )
        return self._client

    async def close(self) -> None:
        if self._client is not None:
            await self._client.close()
            self._client = None

    async def ensure_indices(self) -> None:
        client = await self._get_client()
        use_ik = await self._resolve_use_ik(client)
        segments_settings = _build_index_settings(use_ik)
        segments_mappings = build_segments_index_mappings(use_ik)
        annotations_mappings = build_annotations_index_mappings(use_ik)
        await self._ensure_index(client, self.segments_index, segments_settings, segments_mappings, use_ik)
        await self._ensure_index(
            client, self.annotations_index, segments_settings, annotations_mappings, use_ik,
        )

    async def _resolve_use_ik(self, client: AsyncElasticsearch) -> bool:
        if self._ik_available is True:
            return True

        has_ik_plugin = False
        try:
            plugins = await client.cat.plugins(format='json')
            has_ik_plugin = any(
                'analysis-ik' in (item.get('component') or '').lower()
                for item in (plugins or [])
            )
        except Exception as e:
            logger.debug('读取 Elasticsearch 插件列表失败: %s', e)

        try:
            await client.indices.analyze(body={'tokenizer': 'ik_max_word', 'text': '测试'})
            self._ik_available = True
            if has_ik_plugin:
                logger.info('Elasticsearch IK 分词插件可用 (analysis-ik)')
            else:
                logger.info('Elasticsearch ik_max_word 分词器可用')
            return True
        except Exception as e:
            self._ik_available = False
            if has_ik_plugin:
                logger.error(
                    'Elasticsearch 已安装 analysis-ik 插件，但 ik_max_word 不可用，请检查插件版本是否与 ES 匹配: %s',
                    e,
                )
            else:
                logger.warning(
                    'Elasticsearch 未检测到 IK 分词插件，索引将使用 standard 分词器（中文检索效果可能下降）: %s',
                    e,
                )
            return False

    async def _index_mapping_uses_ik(self, client: AsyncElasticsearch, index_name: str) -> bool:
        if not await client.indices.exists(index=index_name):
            return False
        mapping = await client.indices.get_mapping(index=index_name)
        props = mapping.get(index_name, {}).get('mappings', {}).get('properties', {})
        sample_field = props.get('content') or props.get('question') or {}
        return sample_field.get('analyzer') == 'ik_index'

    async def indices_status(self) -> Dict[str, Any]:
        client = await self._get_client()
        use_ik = await self._resolve_use_ik(client)
        segments_exists = bool(await client.indices.exists(index=self.segments_index))
        annotations_exists = bool(await client.indices.exists(index=self.annotations_index))
        segments_ik = await self._index_mapping_uses_ik(client, self.segments_index)
        annotations_ik = await self._index_mapping_uses_ik(client, self.annotations_index)
        return {
            'ik_available': use_ik,
            'segments_index': self.segments_index,
            'annotations_index': self.annotations_index,
            'segments_exists': segments_exists,
            'annotations_exists': annotations_exists,
            'segments_uses_ik': segments_ik,
            'annotations_uses_ik': annotations_ik,
            'needs_recreate': use_ik and (
                (segments_exists and not segments_ik) or (annotations_exists and not annotations_ik)
            ),
        }

    async def recreate_indices(self) -> None:
        """删除并重建全局全文索引（会清空所有知识库的 ES 数据，需随后全量 rebuild）"""
        client = await self._get_client()
        self._ik_available = None
        use_ik = await self._resolve_use_ik(client)
        for index_name in (self.segments_index, self.annotations_index):
            if await client.indices.exists(index=index_name):
                await client.indices.delete(index=index_name)
                logger.info('Elasticsearch index 已删除: %s', index_name)
        segments_settings = _build_index_settings(use_ik)
        segments_mappings = build_segments_index_mappings(use_ik)
        annotations_mappings = build_annotations_index_mappings(use_ik)
        await self._ensure_index(
            client, self.segments_index, segments_settings, segments_mappings, use_ik,
        )
        await self._ensure_index(
            client, self.annotations_index, segments_settings, annotations_mappings, use_ik,
        )

    async def _ensure_index(
        self,
        client: AsyncElasticsearch,
        index_name: str,
        settings: Dict[str, Any],
        mappings: Dict[str, Any],
        use_ik: bool,
    ) -> None:
        exists = await client.indices.exists(index=index_name)
        if exists:
            return
        try:
            await client.indices.create(
                index=index_name,
                settings=settings,
                mappings=mappings,
            )
            logger.info(
                "Elasticsearch index 已创建: %s (analyzer=%s)",
                index_name,
                "ik" if use_ik else "standard",
            )
        except ApiError as e:
            if e.meta.status == 400 and "resource_already_exists_exception" in str(e):
                logger.debug(f"Elasticsearch index 已存在: {index_name}")
                return
            if use_ik and _is_ik_missing_error(e):
                logger.warning(
                    "创建 index %s 时 IK 不可用，降级为 standard 分词器重试: %s",
                    index_name,
                    e,
                )
                self._ik_available = False
                fallback_settings = _build_index_settings(False)
                fallback_mappings = (
                    build_segments_index_mappings(False)
                    if index_name == self.segments_index
                    else build_annotations_index_mappings(False)
                )
                await self._ensure_index(
                    client, index_name, fallback_settings, fallback_mappings, False,
                )
                return
            logger.error(f"创建 Elasticsearch index 失败: {index_name}, {e}")
            raise
        except Exception as e:
            logger.error(f"创建 Elasticsearch index 失败: {index_name}, {e}")
            raise

    @staticmethod
    def _segment_to_source(doc: SegmentFulltextDocument) -> Dict[str, Any]:
        return {
            "segment_id": doc.segment_id,
            "knowledge_base_id": doc.knowledge_base_id,
            "document_id": doc.document_id,
            "content": doc.content or "",
            "answer": doc.answer or "",
            "keywords": doc.keywords or [],
            "enabled": doc.enabled,
            "embedding_status": doc.embedding_status,
            "position": doc.position,
            "extra_metadata": doc.extra_metadata or {},
        }

    @staticmethod
    def _annotation_to_source(doc: AnnotationFulltextDocument) -> Dict[str, Any]:
        return {
            "annotation_id": doc.annotation_id,
            "knowledge_base_id": doc.knowledge_base_id,
            "question": doc.question or "",
            "answer": doc.answer or "",
            "enabled": doc.enabled,
        }

    async def _bulk_write(self, actions: List[Dict[str, Any]]) -> None:
        if not actions:
            return
        client = await self._get_client()
        _, errors = await async_bulk(
            client,
            actions,
            refresh=False,
            raise_on_error=False,
        )
        if errors:
            logger.warning(f'Elasticsearch bulk 写入部分失败: {len(errors)} 条, 示例: {errors[:2]}')

    async def upsert_segments(self, docs: List[SegmentFulltextDocument]) -> None:
        if not docs:
            return
        actions = []
        for doc in docs:
            actions.append({
                "_op_type": "index",
                "_index": self.segments_index,
                "_id": doc.segment_id,
                "_source": self._segment_to_source(doc),
            })
        await self._bulk_write(actions)

    async def upsert_annotations(self, docs: List[AnnotationFulltextDocument]) -> None:
        if not docs:
            return
        actions = [
            {
                "_op_type": "index",
                "_index": self.annotations_index,
                "_id": doc.annotation_id,
                "_source": self._annotation_to_source(doc),
            }
            for doc in docs
        ]
        await self._bulk_write(actions)

    async def _delete_by_query_safe(self, index: str, query: Dict[str, Any]) -> None:
        client = await self._get_client()
        try:
            await client.delete_by_query(
                index=index,
                query=query,
                refresh=False,
                ignore_unavailable=True,
                allow_no_indices=True,
            )
        except NotFoundError:
            logger.debug(f'Elasticsearch index 不存在，跳过删除: {index}')
        except ApiError as e:
            if not _is_not_found_error(e):
                raise

    async def delete_segments(self, segment_ids: List[str]) -> None:
        if not segment_ids:
            return
        client = await self._get_client()
        actions = [
            {"_op_type": "delete", "_index": self.segments_index, "_id": sid}
            for sid in segment_ids
        ]
        try:
            await async_bulk(
                client,
                actions,
                refresh=False,
                raise_on_error=False,
                ignore_status=(404,),
            )
        except (NotFoundError, ApiError) as e:
            if not _is_not_found_error(e):
                raise

    async def delete_annotations(self, annotation_ids: List[str]) -> None:
        if not annotation_ids:
            return
        client = await self._get_client()
        actions = [
            {"_op_type": "delete", "_index": self.annotations_index, "_id": aid}
            for aid in annotation_ids
        ]
        try:
            await async_bulk(
                client,
                actions,
                refresh=False,
                raise_on_error=False,
                ignore_status=(404,),
            )
        except (NotFoundError, ApiError) as e:
            if not _is_not_found_error(e):
                raise

    async def delete_by_document(self, knowledge_base_id: str, document_id: str) -> None:
        await self._delete_by_query_safe(
            self.segments_index,
            {
                "bool": {
                    "filter": [
                        {"term": {"knowledge_base_id": knowledge_base_id}},
                        {"term": {"document_id": document_id}},
                    ]
                }
            },
        )

    async def delete_by_knowledge_base(self, knowledge_base_id: str) -> None:
        for index in (self.segments_index, self.annotations_index):
            await self._delete_by_query_safe(
                index,
                {"term": {"knowledge_base_id": knowledge_base_id}},
            )

    async def update_segments_enabled_by_document(
        self,
        knowledge_base_id: str,
        document_id: str,
        enabled: bool,
    ) -> None:
        client = await self._get_client()
        try:
            await client.update_by_query(
                index=self.segments_index,
                query={
                    "bool": {
                        "filter": [
                            {"term": {"knowledge_base_id": knowledge_base_id}},
                            {"term": {"document_id": document_id}},
                        ]
                    }
                },
                script={
                    "source": "ctx._source.enabled = params.enabled",
                    "params": {"enabled": enabled},
                },
                refresh=False,
                ignore_unavailable=True,
                allow_no_indices=True,
            )
        except NotFoundError:
            logger.debug(f'Elasticsearch index 不存在，跳过 enabled 更新: {self.segments_index}')
        except ApiError as e:
            if not _is_not_found_error(e):
                raise

    async def _search_safe(self, index: str, body: Dict[str, Any]) -> Dict[str, Any]:
        """管理端搜索：索引不存在时返回空结果"""
        client = await self._get_client()
        try:
            return await client.search(index=index, body=body)
        except (NotFoundError, ApiError) as e:
            if _is_not_found_error(e):
                logger.warning(f'Elasticsearch index 不存在: {index}')
                return {"hits": {"hits": [], "total": {"value": 0}}}
            raise

    async def _search_or_raise(self, index: str, body: Dict[str, Any]) -> Dict[str, Any]:
        """RAG 检索：索引不存在或连接失败时抛出异常"""
        client = await self._get_client()
        try:
            return await client.search(index=index, body=body)
        except (NotFoundError, ApiError) as e:
            if _is_not_found_error(e):
                raise RuntimeError(
                    'Elasticsearch 全文索引不存在，请先执行 POST /api/ai/knowledge/{kb_id}/fulltext/rebuild'
                ) from e
            raise

    async def search_segments(
        self,
        query: str,
        knowledge_base_ids: List[str],
        top_k: int = 10,
        metadata_filter: Optional[Dict[str, Any]] = None,
        enabled: bool = True,
        term_keywords: Optional[List[str]] = None,
        exclude_segment_ids: Optional[List[str]] = None,
    ) -> List[FulltextSearchHit]:
        if not query or not knowledge_base_ids:
            return []

        body = build_segment_search_query(
            query=query,
            knowledge_base_ids=knowledge_base_ids,
            top_k=top_k,
            metadata_filter=metadata_filter,
            enabled=enabled,
            term_keywords=term_keywords,
            exclude_segment_ids=exclude_segment_ids,
        )
        response = await self._search_or_raise(self.segments_index, body)
        hits = response.get("hits", {}).get("hits", [])
        normalized = normalize_scores(hits)

        results = []
        for hit, score in zip(hits, normalized):
            source = hit.get("_source", {})
            results.append(FulltextSearchHit(
                id=source.get("segment_id") or hit.get("_id", ""),
                score=round(score, 4),
                payload=source,
            ))
        return results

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
        term_keywords: Optional[List[str]] = None,
    ) -> AdminSearchResult:
        body = build_segment_admin_search_query(
            knowledge_base_id=knowledge_base_id,
            keyword=keyword,
            page=page,
            page_size=page_size,
            enabled=enabled,
            embedding_status=embedding_status,
            metadata_key=metadata_key,
            metadata_value=metadata_value,
            document_id=document_id,
            term_keywords=term_keywords,
        )
        response = await self._search_safe(self.segments_index, body)
        hits = response.get("hits", {}).get("hits", [])
        total = response.get("hits", {}).get("total", 0)
        if isinstance(total, dict):
            total = total.get("value", 0)
        ids = [
            hit.get("_source", {}).get("segment_id") or hit.get("_id", "")
            for hit in hits
        ]
        return AdminSearchResult(ids=ids, total=int(total))

    async def search_annotations_admin(
        self,
        knowledge_base_id: str,
        keyword: str,
        page: int = 1,
        page_size: int = 20,
    ) -> AdminSearchResult:
        body = build_annotation_admin_search_query(
            knowledge_base_id=knowledge_base_id,
            keyword=keyword,
            page=page,
            page_size=page_size,
        )
        response = await self._search_safe(self.annotations_index, body)
        hits = response.get("hits", {}).get("hits", [])
        total = response.get("hits", {}).get("total", 0)
        if isinstance(total, dict):
            total = total.get("value", 0)
        ids = [
            hit.get("_source", {}).get("annotation_id") or hit.get("_id", "")
            for hit in hits
        ]
        return AdminSearchResult(ids=ids, total=int(total))

    async def refresh_indices(self) -> None:
        """刷新索引，使写入立即可搜（重建/批量导入后调用）"""
        client = await self._get_client()
        for index in (self.segments_index, self.annotations_index):
            try:
                if await client.indices.exists(index=index):
                    await client.indices.refresh(index=index)
            except (NotFoundError, ApiError) as e:
                if not _is_not_found_error(e):
                    raise

    async def health_check(self) -> bool:
        try:
            client = await self._get_client()
            return bool(await client.ping())
        except Exception as e:
            logger.error(f"Elasticsearch 健康检查失败: {e}")
            return False
