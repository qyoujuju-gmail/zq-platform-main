"""
Elasticsearch 查询 DSL 构建工具（便于单元测试）
"""
from typing import Any, Dict, List, Optional


def build_metadata_filter_clauses(metadata_filter: Optional[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """将 metadata_filter 映射为 flattened 字段 term 查询"""
    if not metadata_filter:
        return []

    clauses = []
    for key, value in metadata_filter.items():
        if value is None:
            continue
        field_name = f"extra_metadata.{key}"
        if isinstance(value, list):
            clauses.append({"terms": {field_name: [str(v) for v in value]}})
        else:
            clauses.append({"term": {field_name: str(value)}})
    return clauses


def _build_text_search_bool(
    query: str,
    term_keywords: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """构建全文检索 bool 子句"""
    multi_match = {
        "multi_match": {
            "query": query,
            "fields": ["content^2", "answer", "keywords^3"],
            "type": "best_fields",
            "analyzer": "ik_search",
        }
    }
    if not term_keywords:
        return {"must": [multi_match]}
    return {
        "should": [
            multi_match,
            {"terms": {"keywords": term_keywords, "boost": 3.0}},
        ],
        "minimum_should_match": 1,
    }


def build_segment_search_query(
    query: str,
    knowledge_base_ids: List[str],
    top_k: int,
    metadata_filter: Optional[Dict[str, Any]] = None,
    enabled: bool = True,
    term_keywords: Optional[List[str]] = None,
    exclude_segment_ids: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """构建 RAG 分段全文检索查询"""
    filter_clauses: List[Dict[str, Any]] = [
        {"terms": {"knowledge_base_id": knowledge_base_ids}},
        {"term": {"enabled": enabled}},
    ]
    filter_clauses.extend(build_metadata_filter_clauses(metadata_filter))
    if exclude_segment_ids:
        filter_clauses.append({
            "bool": {
                "must_not": [{"terms": {"segment_id": exclude_segment_ids}}],
            }
        })
    text_search = _build_text_search_bool(query, term_keywords)

    return {
        "size": top_k,
        "query": {
            "bool": {
                "filter": filter_clauses,
                **text_search,
            }
        },
    }


def build_segment_admin_search_query(
    knowledge_base_id: str,
    keyword: str,
    page: int,
    page_size: int,
    enabled: Optional[bool] = None,
    embedding_status: Optional[str] = None,
    metadata_key: Optional[str] = None,
    metadata_value: Optional[str] = None,
    document_id: Optional[str] = None,
    term_keywords: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """构建管理端分段搜索查询"""
    filter_clauses: List[Dict[str, Any]] = [
        {"term": {"knowledge_base_id": knowledge_base_id}},
    ]
    if enabled is not None:
        filter_clauses.append({"term": {"enabled": enabled}})
    if embedding_status:
        filter_clauses.append({"term": {"embedding_status": embedding_status}})
    if document_id:
        filter_clauses.append({"term": {"document_id": document_id}})
    if metadata_key and metadata_value is not None:
        filter_clauses.append({"term": {f"extra_metadata.{metadata_key}": str(metadata_value)}})
    elif metadata_key:
        filter_clauses.append({"exists": {"field": f"extra_metadata.{metadata_key}"}})

    offset = max(page - 1, 0) * page_size
    text_search = _build_text_search_bool(keyword, term_keywords)
    return {
        "from": offset,
        "size": page_size,
        "track_total_hits": True,
        "query": {
            "bool": {
                "filter": filter_clauses,
                **text_search,
            }
        },
        "sort": [{"position": {"order": "asc", "missing": "_last"}}],
    }


def build_annotation_admin_search_query(
    knowledge_base_id: str,
    keyword: str,
    page: int,
    page_size: int,
) -> Dict[str, Any]:
    """构建管理端标注搜索查询"""
    offset = max(page - 1, 0) * page_size
    return {
        "from": offset,
        "size": page_size,
        "track_total_hits": True,
        "query": {
            "bool": {
                "filter": [{"term": {"knowledge_base_id": knowledge_base_id}}],
                "must": [
                    {
                        "multi_match": {
                            "query": keyword,
                            "fields": ["question^2", "answer"],
                            "type": "best_fields",
                            "analyzer": "ik_search",
                        }
                    }
                ],
            }
        },
    }


def _extract_hit_score(hit: Any) -> float:
    if isinstance(hit, dict):
        return float(hit.get("_score") or 0)
    return float(getattr(hit, "score", 0) or 0)


def normalize_scores(hits: List[Any]) -> List[float]:
    """将 ES 分数归一化到 0-1（batch 内 max 归一化）"""
    if not hits:
        return []
    max_score = max(_extract_hit_score(hit) for hit in hits)
    if max_score <= 0:
        return [0.0 for _ in hits]
    return [min(_extract_hit_score(hit) / max_score, 1.0) for hit in hits]
