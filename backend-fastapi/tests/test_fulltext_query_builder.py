"""Elasticsearch 全文检索 query builder 单元测试"""
from ai_platform.knowledge.fulltext_store.query_builder import (
    build_annotation_admin_search_query,
    build_metadata_filter_clauses,
    build_segment_admin_search_query,
    build_segment_search_query,
    normalize_scores,
)


class _Hit:
    def __init__(self, score: float):
        self.score = score


def test_build_metadata_filter_clauses():
    clauses = build_metadata_filter_clauses({"source": "manual", "tags": ["a", "b"]})
    assert {"term": {"extra_metadata.source": "manual"}} in clauses
    assert {"terms": {"extra_metadata.tags": ["a", "b"]}} in clauses


def test_build_segment_search_query():
    body = build_segment_search_query(
        query="知识库检索",
        knowledge_base_ids=["kb1", "kb2"],
        top_k=5,
        metadata_filter={"source": "pdf"},
    )
    assert body["size"] == 5
    assert {"terms": {"knowledge_base_id": ["kb1", "kb2"]}} in body["query"]["bool"]["filter"]
    assert body["query"]["bool"]["must"][0]["multi_match"]["query"] == "知识库检索"


def test_build_segment_admin_search_query():
    body = build_segment_admin_search_query(
        knowledge_base_id="kb1",
        keyword="测试",
        page=2,
        page_size=10,
        enabled=True,
        embedding_status="completed",
        document_id="doc1",
    )
    assert body["from"] == 10
    assert body["size"] == 10
    assert {"term": {"document_id": "doc1"}} in body["query"]["bool"]["filter"]

    exists_body = build_segment_admin_search_query(
        knowledge_base_id="kb1",
        keyword="测试",
        page=1,
        page_size=10,
        metadata_key="source",
    )
    assert {"exists": {"field": "extra_metadata.source"}} in exists_body["query"]["bool"]["filter"]


def test_build_annotation_admin_search_query():
    body = build_annotation_admin_search_query(
        knowledge_base_id="kb1",
        keyword="FAQ",
        page=1,
        page_size=20,
    )
    assert body["query"]["bool"]["must"][0]["multi_match"]["fields"] == ["question^2", "answer"]


def test_normalize_scores():
    hits = [_Hit(2.0), _Hit(1.0), _Hit(0.0)]
    scores = normalize_scores(hits)
    assert scores == [1.0, 0.5, 0.0]

    dict_hits = [{"_score": 4.0}, {"_score": 2.0}]
    assert normalize_scores(dict_hits) == [1.0, 0.5]

    assert normalize_scores([]) == []
