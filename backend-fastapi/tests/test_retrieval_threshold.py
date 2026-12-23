"""检索阈值策略单元测试"""
from ai_platform.knowledge.services.retrieval_service import (
    RRF_K,
    resolve_vector_recall_threshold,
    should_filter_by_score_threshold,
    RetrievalService,
)
from ai_platform.knowledge.schemas.segment_schema import RetrievalResult


def test_resolve_vector_recall_threshold_vector_mode():
    assert resolve_vector_recall_threshold('vector', 0.55) == 0.55


def test_resolve_vector_recall_threshold_hybrid_mode():
    assert resolve_vector_recall_threshold('hybrid', 0.55) == 0.0


def test_resolve_vector_recall_threshold_fulltext_mode():
    assert resolve_vector_recall_threshold('fulltext', 0.55) == 0.0


def test_should_filter_vector_mode_without_rerank():
    assert should_filter_by_score_threshold(
        'vector',
        rerank_enabled=False,
        rerank_model_id=None,
    ) is True


def test_should_filter_fulltext_mode_without_rerank():
    assert should_filter_by_score_threshold(
        'fulltext',
        rerank_enabled=False,
        rerank_model_id=None,
    ) is True


def test_should_not_filter_hybrid_without_rerank():
    assert should_filter_by_score_threshold(
        'hybrid',
        rerank_enabled=False,
        rerank_model_id=None,
    ) is False


def test_should_not_filter_when_rerank_enabled():
    assert should_filter_by_score_threshold(
        'hybrid',
        rerank_enabled=True,
        rerank_model_id='model-1',
    ) is False


def test_rrf_merge_single_channel_max_score_is_half():
    service = RetrievalService.__new__(RetrievalService)
    vector_only = [
        RetrievalResult(
            segment_id='seg-1',
            document_id='doc-1',
            knowledge_base_id='kb-1',
            content='注意事项',
            score=0.82,
        )
    ]
    merged = service._rrf_merge(vector_only, [])
    assert len(merged) == 1
    assert merged[0].score == round(1.0 / (RRF_K + 1) / (2.0 / (RRF_K + 1)), 4)
    assert merged[0].score == 0.5


def test_rrf_merge_dual_channel_top_score_is_one():
    service = RetrievalService.__new__(RetrievalService)
    shared = RetrievalResult(
        segment_id='seg-1',
        document_id='doc-1',
        knowledge_base_id='kb-1',
        content='注意事项',
        score=0.82,
    )
    merged = service._rrf_merge([shared], [shared])
    assert merged[0].score == 1.0
