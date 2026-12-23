"""
知识库术语服务
"""
import logging
from typing import List, Optional, Tuple

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from ai_platform.knowledge.models import KnowledgeSegment, KnowledgeTerm
from ai_platform.knowledge.services.fulltext_sync_service import sync_segments
from ai_platform.knowledge.services.keyword_service import build_keyword_source_text, extract_keywords

logger = logging.getLogger(__name__)


class TermService:
    def __init__(self, db: AsyncSession):
        self._db = db

    async def get_term_contents(self, knowledge_base_id: str) -> List[str]:
        result = await self._db.execute(
            select(KnowledgeTerm.content).where(
                KnowledgeTerm.knowledge_base_id == knowledge_base_id,
                KnowledgeTerm.is_deleted == False,
            )
        )
        return [row[0] for row in result.all() if row[0]]

    async def get_term_contents_for_kbs(self, knowledge_base_ids: List[str]) -> List[str]:
        if not knowledge_base_ids:
            return []
        result = await self._db.execute(
            select(KnowledgeTerm.content).where(
                KnowledgeTerm.knowledge_base_id.in_(knowledge_base_ids),
                KnowledgeTerm.is_deleted == False,
            )
        )
        return list({row[0] for row in result.all() if row[0]})

    async def list_terms(
        self,
        knowledge_base_id: str,
        page: int = 1,
        page_size: int = 20,
        keyword: Optional[str] = None,
    ) -> Tuple[List[KnowledgeTerm], int]:
        query = select(KnowledgeTerm).where(
            KnowledgeTerm.knowledge_base_id == knowledge_base_id,
            KnowledgeTerm.is_deleted == False,
        )
        if keyword:
            query = query.where(KnowledgeTerm.content.ilike(f'%{keyword.strip()}%'))

        count_result = await self._db.execute(select(func.count()).select_from(query.subquery()))
        total = count_result.scalar() or 0

        query = query.order_by(KnowledgeTerm.sys_create_datetime.desc())
        query = query.offset((page - 1) * page_size).limit(page_size)
        result = await self._db.execute(query)
        return list(result.scalars().all()), total

    async def batch_create(self, knowledge_base_id: str, contents: List[str]) -> List[KnowledgeTerm]:
        normalized = []
        seen = set()
        for content in contents:
            value = (content or '').strip()
            if not value or value in seen:
                continue
            seen.add(value)
            normalized.append(value[:256])

        if not normalized:
            return []

        existing_result = await self._db.execute(
            select(KnowledgeTerm.content).where(
                KnowledgeTerm.knowledge_base_id == knowledge_base_id,
                KnowledgeTerm.is_deleted == False,
                KnowledgeTerm.content.in_(normalized),
            )
        )
        existing = {row[0] for row in existing_result.all()}

        deleted_result = await self._db.execute(
            select(KnowledgeTerm).where(
                KnowledgeTerm.knowledge_base_id == knowledge_base_id,
                KnowledgeTerm.is_deleted == True,
                KnowledgeTerm.content.in_(normalized),
            )
        )
        deleted_terms = {}
        for term in deleted_result.scalars().all():
            if term.content in deleted_terms:
                await self._db.delete(term)
                continue
            deleted_terms[term.content] = term

        created: List[KnowledgeTerm] = []
        for content in normalized:
            if content in existing:
                continue
            if content in deleted_terms:
                term = deleted_terms[content]
                term.is_deleted = False
                created.append(term)
                continue
            term = KnowledgeTerm(
                knowledge_base_id=knowledge_base_id,
                content=content,
            )
            self._db.add(term)
            created.append(term)

        if created:
            await self._db.commit()
            for term in created:
                await self._db.refresh(term)
        return created

    async def update_term(self, knowledge_base_id: str, term_id: str, content: str) -> Optional[KnowledgeTerm]:
        result = await self._db.execute(
            select(KnowledgeTerm).where(
                KnowledgeTerm.id == term_id,
                KnowledgeTerm.knowledge_base_id == knowledge_base_id,
                KnowledgeTerm.is_deleted == False,
            )
        )
        term = result.scalar_one_or_none()
        if not term:
            return None

        value = content.strip()[:256]
        if not value:
            return None

        soft_deleted_result = await self._db.execute(
            select(KnowledgeTerm).where(
                KnowledgeTerm.knowledge_base_id == knowledge_base_id,
                KnowledgeTerm.content == value,
                KnowledgeTerm.id != term_id,
                KnowledgeTerm.is_deleted == True,
            )
        )
        for stale_term in soft_deleted_result.scalars().all():
            await self._db.delete(stale_term)

        duplicate_result = await self._db.execute(
            select(KnowledgeTerm.id).where(
                KnowledgeTerm.knowledge_base_id == knowledge_base_id,
                KnowledgeTerm.content == value,
                KnowledgeTerm.id != term_id,
                KnowledgeTerm.is_deleted == False,
            )
        )
        if duplicate_result.scalar_one_or_none():
            raise ValueError('术语已存在')

        term.content = value
        await self._db.commit()
        await self._db.refresh(term)
        return term

    async def delete_term(self, knowledge_base_id: str, term_id: str) -> bool:
        result = await self._db.execute(
            select(KnowledgeTerm).where(
                KnowledgeTerm.id == term_id,
                KnowledgeTerm.knowledge_base_id == knowledge_base_id,
                KnowledgeTerm.is_deleted == False,
            )
        )
        term = result.scalar_one_or_none()
        if not term:
            return False
        term.is_deleted = True
        await self._db.commit()
        return True

    async def batch_delete(self, knowledge_base_id: str, term_ids: List[str]) -> int:
        if not term_ids:
            return 0
        result = await self._db.execute(
            update(KnowledgeTerm)
            .where(
                KnowledgeTerm.knowledge_base_id == knowledge_base_id,
                KnowledgeTerm.id.in_(term_ids),
                KnowledgeTerm.is_deleted == False,
            )
            .values(is_deleted=True)
        )
        await self._db.commit()
        return result.rowcount or 0

    async def export_terms(
        self,
        knowledge_base_id: str,
        term_ids: Optional[List[str]] = None,
    ) -> str:
        query = select(KnowledgeTerm.content).where(
            KnowledgeTerm.knowledge_base_id == knowledge_base_id,
            KnowledgeTerm.is_deleted == False,
        )
        if term_ids:
            query = query.where(KnowledgeTerm.id.in_(term_ids))
        query = query.order_by(KnowledgeTerm.sys_create_datetime.desc())
        result = await self._db.execute(query)
        return '\n'.join(row[0] for row in result.all() if row[0])

    async def refresh_segment_keywords(self, knowledge_base_id: str) -> dict:
        """重新提取全库分段关键词并同步 ES"""
        terms = await self.get_term_contents(knowledge_base_id)
        seg_result = await self._db.execute(
            select(KnowledgeSegment).where(
                KnowledgeSegment.knowledge_base_id == knowledge_base_id,
                KnowledgeSegment.is_deleted == False,
            )
        )
        segments = list(seg_result.scalars().all())
        if not segments:
            return {'segment_count': 0}

        for segment in segments:
            source_text = build_keyword_source_text(segment.content, segment.answer)
            segment.keywords = extract_keywords(source_text, termbase=terms)

        await self._db.commit()

        batch_size = 200
        for start in range(0, len(segments), batch_size):
            batch = segments[start:start + batch_size]
            try:
                await sync_segments(batch)
            except Exception as exc:
                logger.warning(f'同步分段关键词到 Elasticsearch 失败: {exc}')

        return {'segment_count': len(segments)}
