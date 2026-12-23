"""Tests for hierarchical chunking and text_to_chunk."""
from ai_platform.knowledge.chunking.hierarchical import (
    hierarchical_chunk,
    should_use_hierarchical,
    flatten_to_segments,
)
from ai_platform.knowledge.chunking.text_to_chunk import text_to_chunk


def test_text_to_chunk_splits_long_text():
    text = "第一句内容。" * 80
    chunks = text_to_chunk(text, chunk_size=120)
    assert len(chunks) > 1
    assert all(len(chunk) <= 120 for chunk in chunks)


def test_should_use_hierarchical():
    assert should_use_hierarchical('recursive', 4096, 500) is True
    assert should_use_hierarchical('qa', 4096, 500) is False
    assert should_use_hierarchical('recursive', 500, 500) is False


def test_deduplicate_by_paragraph_keeps_best_score():
    from ai_platform.knowledge.schemas.segment_schema import RetrievalResult
    from ai_platform.knowledge.services.retrieval_service import RetrievalService

    results = [
        RetrievalResult(
            segment_id='s1', document_id='d1', knowledge_base_id='kb1',
            content='a', score=0.7, paragraph_id='p1',
        ),
        RetrievalResult(
            segment_id='s2', document_id='d1', knowledge_base_id='kb1',
            content='b', score=0.9, paragraph_id='p1',
        ),
        RetrievalResult(
            segment_id='s3', document_id='d1', knowledge_base_id='kb1',
            content='c', score=0.8, paragraph_id='p2',
        ),
    ]
    deduped = RetrievalService._deduplicate_by_paragraph(results)
    assert len(deduped) == 2
    assert {item.segment_id for item in deduped} == {'s2', 's3'}


def test_get_context_content_prefers_parent_content():
    from ai_platform.knowledge.schemas.segment_schema import RetrievalResult
    from ai_platform.knowledge.services.retrieval_service import RetrievalService

    result = RetrievalResult(
        segment_id='seg1',
        document_id='doc1',
        knowledge_base_id='kb1',
        content='small chunk',
        parent_content='full paragraph content',
        score=0.9,
    )
    assert RetrievalService.get_context_content(result) == 'full paragraph content'
    result.parent_content = None
    assert RetrievalService.get_context_content(result) == 'small chunk'


def test_format_paragraph_display_content_avoids_duplicate_title():
    from ai_platform.knowledge.services.retrieval_service import RetrievalService

    content = '## 标题一\n这是正文内容。'
    assert RetrievalService._format_paragraph_display_content('## 标题一', content) == content
    assert RetrievalService._format_paragraph_display_content('标题一', content) == content
    assert RetrievalService._format_paragraph_display_content(
        '独立标题', '正文'
    ) == '独立标题\n正文'


def test_rerank_uses_context_content(monkeypatch):
    import asyncio

    from ai_platform.knowledge.schemas.segment_schema import RetrievalResult
    from ai_platform.knowledge.services.retrieval_service import RetrievalService

    captured_documents = []

    class _FakeRerankService:
        def __init__(self, _db):
            pass

        async def rerank(self, model_id, query, documents, top_n):
            captured_documents.extend(documents)
            return []

    monkeypatch.setattr(
        'ai_platform.knowledge.services.rerank_service.RerankService',
        _FakeRerankService,
    )

    results = [
        RetrievalResult(
            segment_id='s1',
            document_id='d1',
            knowledge_base_id='kb1',
            content='small chunk',
            parent_content='full paragraph content for rerank',
            score=0.8,
        ),
    ]

    async def _run():
        service = RetrievalService(None)
        await service._rerank_results('query', results, 'model1', 1)

    asyncio.run(_run())
    assert captured_documents == ['full paragraph content for rerank']


def test_hierarchical_chunk_creates_nested_segments():
    text = ("# 标题一\n" + "这是测试段落。" * 200 + "\n\n") * 3
    paragraphs = hierarchical_chunk(
        text,
        strategy='markdown',
        paragraph_size=1200,
        chunk_size=200,
    )
    assert paragraphs
    assert all(len(p.segments) >= 1 for p in paragraphs)
    flat = flatten_to_segments(paragraphs)
    assert len(flat) >= len(paragraphs)
    assert flat[0].metadata.get('paragraph_position') == 0
