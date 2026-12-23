"""
全文检索索引同步服务

封装 segment/annotation 与 Elasticsearch 之间的同步逻辑。
"""
import logging
from typing import List, Optional

from ai_platform.knowledge.fulltext_store import (
    AnnotationFulltextDocument,
    SegmentFulltextDocument,
    get_fulltext_store,
)
from ai_platform.knowledge.models import KnowledgeAnnotation, KnowledgeBase, KnowledgeSegment

logger = logging.getLogger(__name__)


def segment_to_fulltext_doc(segment: KnowledgeSegment) -> SegmentFulltextDocument:
    """将分段 ORM 对象转换为 ES 文档"""
    return SegmentFulltextDocument(
        segment_id=str(segment.id),
        knowledge_base_id=str(segment.knowledge_base_id),
        document_id=str(segment.document_id),
        content=segment.content or "",
        answer=segment.answer,
        keywords=segment.keywords if isinstance(segment.keywords, list) else None,
        enabled=bool(segment.enabled),
        embedding_status=segment.embedding_status or "pending",
        position=segment.position or 0,
        extra_metadata=dict(segment.extra_metadata) if segment.extra_metadata else None,
    )


def annotation_to_fulltext_doc(annotation: KnowledgeAnnotation) -> AnnotationFulltextDocument:
    """将标注 ORM 对象转换为 ES 文档"""
    return AnnotationFulltextDocument(
        annotation_id=str(annotation.id),
        knowledge_base_id=str(annotation.knowledge_base_id),
        question=annotation.question or "",
        answer=annotation.answer or "",
        enabled=bool(annotation.enabled),
    )


async def sync_segments(segments: List[KnowledgeSegment]) -> None:
    """批量同步分段到 ES"""
    if not segments:
        return
    try:
        store = get_fulltext_store()
        docs = [segment_to_fulltext_doc(seg) for seg in segments]
        await store.upsert_segments(docs)
    except Exception as e:
        logger.warning(f'同步分段到 Elasticsearch 失败: {e}')


async def sync_segment(segment: KnowledgeSegment) -> None:
    """同步单个分段到 ES"""
    await sync_segments([segment])


async def sync_annotations(annotations: List[KnowledgeAnnotation]) -> None:
    """批量同步标注到 ES"""
    if not annotations:
        return
    try:
        store = get_fulltext_store()
        docs = [annotation_to_fulltext_doc(item) for item in annotations]
        await store.upsert_annotations(docs)
    except Exception as e:
        logger.warning(f'同步标注到 Elasticsearch 失败: {e}')


async def sync_annotation(annotation: KnowledgeAnnotation) -> None:
    """同步单个标注到 ES"""
    await sync_annotations([annotation])


async def delete_segments(segment_ids: List[str]) -> None:
    """从 ES 删除分段"""
    if not segment_ids:
        return
    try:
        store = get_fulltext_store()
        await store.delete_segments(segment_ids)
    except Exception as e:
        logger.warning(f'从 Elasticsearch 删除分段失败: {e}')


async def delete_annotations(annotation_ids: List[str]) -> None:
    """从 ES 删除标注"""
    if not annotation_ids:
        return
    try:
        store = get_fulltext_store()
        await store.delete_annotations(annotation_ids)
    except Exception as e:
        logger.warning(f'从 Elasticsearch 删除标注失败: {e}')


async def delete_by_document(knowledge_base_id: str, document_id: str) -> None:
    """从 ES 删除文档下所有分段"""
    try:
        store = get_fulltext_store()
        await store.delete_by_document(knowledge_base_id, document_id)
    except Exception as e:
        logger.warning(f'从 Elasticsearch 删除文档分段失败: {e}')


async def delete_by_knowledge_base(knowledge_base_id: str) -> None:
    """从 ES 删除知识库下所有分段与标注"""
    try:
        store = get_fulltext_store()
        await store.delete_by_knowledge_base(knowledge_base_id)
    except Exception as e:
        logger.warning(f'从 Elasticsearch 删除知识库全文索引失败: {e}')


async def update_segments_enabled_by_document(
    knowledge_base_id: str,
    document_id: str,
    enabled: bool,
) -> None:
    """按文档更新 ES 中分段 enabled 状态"""
    try:
        store = get_fulltext_store()
        await store.update_segments_enabled_by_document(
            knowledge_base_id, document_id, enabled
        )
    except Exception as e:
        logger.warning(f'更新 Elasticsearch 分段 enabled 失败: {e}')


async def rebuild_knowledge_base(db, knowledge_base_id: str) -> dict:
    """从业务数据库全量重建知识库全文索引"""
    from sqlalchemy import select

    kb_result = await db.execute(
        select(KnowledgeBase).where(
            KnowledgeBase.id == knowledge_base_id,
            KnowledgeBase.is_deleted == False,
        )
    )
    kb = kb_result.scalar_one_or_none()
    if not kb:
        raise ValueError('知识库不存在')

    store = get_fulltext_store()
    if hasattr(store, 'indices_status'):
        status = await store.indices_status()
        if status.get('needs_recreate'):
            raise ValueError(
                'Elasticsearch 全文索引 mapping 未启用 IK 分词，'
                '请先执行 POST /api/ai/knowledge/fulltext/recreate-indices 重建全局索引'
            )
    await store.ensure_indices()
    await store.delete_by_knowledge_base(knowledge_base_id)

    seg_result = await db.execute(
        select(KnowledgeSegment).where(
            KnowledgeSegment.knowledge_base_id == knowledge_base_id,
            KnowledgeSegment.is_deleted == False,
        )
    )
    segments = list(seg_result.scalars().all())

    if segments:
        from ai_platform.knowledge.services.keyword_service import build_keyword_source_text, extract_keywords
        from ai_platform.knowledge.services.term_service import TermService

        terms = await TermService(db).get_term_contents(knowledge_base_id)
        for segment in segments:
            source_text = build_keyword_source_text(segment.content, segment.answer)
            segment.keywords = extract_keywords(source_text, termbase=terms)
        await db.commit()

    ann_result = await db.execute(
        select(KnowledgeAnnotation).where(
            KnowledgeAnnotation.knowledge_base_id == knowledge_base_id,
            KnowledgeAnnotation.is_deleted == False,
        )
    )
    annotations = list(ann_result.scalars().all())

    batch_size = 200
    for i in range(0, len(segments), batch_size):
        await store.upsert_segments([
            segment_to_fulltext_doc(seg) for seg in segments[i:i + batch_size]
        ])

    for i in range(0, len(annotations), batch_size):
        await store.upsert_annotations([
            annotation_to_fulltext_doc(item) for item in annotations[i:i + batch_size]
        ])

    if hasattr(store, 'refresh_indices'):
        await store.refresh_indices()

    return {
        'segment_count': len(segments),
        'annotation_count': len(annotations),
    }


async def rebuild_all_knowledge_bases(db) -> dict:
    """重建所有知识库的全文索引"""
    from sqlalchemy import select

    from ai_platform.knowledge.models import KnowledgeBase

    kb_result = await db.execute(
        select(KnowledgeBase.id).where(KnowledgeBase.is_deleted == False)
    )
    kb_ids = [row[0] for row in kb_result.all()]

    total_segments = 0
    total_annotations = 0
    for kb_id in kb_ids:
        stats = await rebuild_knowledge_base(db, kb_id)
        total_segments += stats['segment_count']
        total_annotations += stats['annotation_count']

    return {
        'knowledge_base_count': len(kb_ids),
        'segment_count': total_segments,
        'annotation_count': total_annotations,
    }
