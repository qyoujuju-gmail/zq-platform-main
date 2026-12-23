"""
全文检索存储模块

提供可插拔的全文检索后端，当前实现 Elasticsearch。
"""
from ai_platform.knowledge.fulltext_store.base import (
    AdminSearchResult,
    AnnotationFulltextDocument,
    BaseFulltextStore,
    FulltextSearchHit,
    SegmentFulltextDocument,
)
from ai_platform.knowledge.fulltext_store.elasticsearch_store import ElasticsearchFulltextStore

__all__ = [
    'AdminSearchResult',
    'AnnotationFulltextDocument',
    'BaseFulltextStore',
    'ElasticsearchFulltextStore',
    'FulltextSearchHit',
    'SegmentFulltextDocument',
    'get_fulltext_store',
]

_fulltext_store_instance: BaseFulltextStore | None = None


def get_fulltext_store() -> BaseFulltextStore:
    """工厂函数：根据配置获取全文检索实例（单例）"""
    global _fulltext_store_instance
    if _fulltext_store_instance is not None:
        return _fulltext_store_instance

    from app.config import settings

    store_type = getattr(settings, 'FULLTEXT_STORE_TYPE', 'elasticsearch')

    if store_type == 'elasticsearch':
        _fulltext_store_instance = ElasticsearchFulltextStore(
            host=getattr(settings, 'ES_HOST', 'localhost'),
            port=getattr(settings, 'ES_PORT', 9200),
            username=getattr(settings, 'ES_USERNAME', None),
            password=getattr(settings, 'ES_PASSWORD', None),
            index_prefix=getattr(settings, 'ES_INDEX_PREFIX', 'zq_knowledge'),
            use_ssl=getattr(settings, 'ES_USE_SSL', False),
        )
    else:
        raise ValueError(f'不支持的全文检索类型: {store_type}')

    return _fulltext_store_instance
