"""Web 文档同步服务"""
import logging
from typing import Optional
from urllib.parse import urlparse, urlunparse

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm.attributes import flag_modified

from ai_platform.knowledge.models import KnowledgeBase, KnowledgeDocument
from ai_platform.knowledge.parsing.service import DocumentParseService
from ai_platform.knowledge.parsing.web.crawler import WebCrawler, get_web_crawler

logger = logging.getLogger(__name__)


class WebSyncService:
    def __init__(self, db: AsyncSession):
        self._db = db
        self._parser = DocumentParseService(db)
        self._crawler = get_web_crawler()

    async def sync_url(
        self,
        knowledge_base_id: str,
        url: str,
        *,
        selector: str = '',
        document_name: Optional[str] = None,
        document_id: Optional[str] = None,
    ) -> KnowledgeDocument:
        kb_result = await self._db.execute(
            select(KnowledgeBase).where(
                KnowledgeBase.id == knowledge_base_id,
                KnowledgeBase.is_deleted == False,
            )
        )
        kb = kb_result.scalar_one_or_none()
        if not kb:
            raise ValueError(f'知识库不存在: {knowledge_base_id}')

        paragraph_size = kb.paragraph_size or 4096
        existing: Optional[KnowledgeDocument] = None

        if document_id:
            doc_result = await self._db.execute(
                select(KnowledgeDocument).where(
                    KnowledgeDocument.id == document_id,
                    KnowledgeDocument.knowledge_base_id == knowledge_base_id,
                    KnowledgeDocument.is_deleted == False,
                )
            )
            existing = doc_result.scalar_one_or_none()
            if not existing:
                raise ValueError('文档不存在')
            if not selector:
                selector = (existing.source_meta or {}).get('selector', '')
            if not document_name:
                document_name = existing.name

        html, final_url = await self._crawler.fetch_page(url)
        parse_result = await self._parser.parse_web_content(
            html,
            name=document_name or final_url,
            source_url=final_url,
            selector=selector,
            limit=paragraph_size,
        )

        if not existing:
            existing = (
                await self._find_by_source_url(knowledge_base_id, url)
                or await self._find_by_source_url(knowledge_base_id, final_url)
            )

        if existing:
            doc = existing
            doc.name = document_name or doc.name
            if doc.source_meta is None:
                doc.source_meta = {}
            doc.source_meta.update({'source_url': final_url, 'selector': selector})
            flag_modified(doc, 'source_meta')
        else:
            doc = KnowledgeDocument(
                knowledge_base_id=knowledge_base_id,
                file_id=None,
                name=document_name or final_url,
                file_type='web',
                source_type='web',
                source_meta={'source_url': final_url, 'selector': selector},
                status='pending',
            )
            self._db.add(doc)
            await self._db.flush()

        from ai_platform.knowledge.services.indexing_service import IndexingService
        await IndexingService(self._db).index_from_parse_result(
            knowledge_base_id, str(doc.id), parse_result, source_type='web',
        )
        return doc

    async def crawl_and_import(
        self,
        knowledge_base_id: str,
        root_url: str,
        *,
        selector: str = '',
        follow_links: bool = True,
    ) -> list:
        html, base_url = await self._crawler.fetch_page(root_url)
        docs = []
        urls = [root_url]
        if follow_links:
            urls = [link.url for link in self._crawler.extract_links(base_url, html)]
            if root_url not in urls:
                urls.insert(0, root_url)
        for u in urls:
            try:
                doc = await self.sync_url(knowledge_base_id, u, selector=selector)
                docs.append(doc)
            except Exception as e:
                logger.warning(f'Web 导入失败 {u}: {e}')
        return docs

    @staticmethod
    def _normalize_url(url: str) -> str:
        parsed = urlparse(url.strip())
        netloc = parsed.netloc.lower()
        if netloc.startswith('www.'):
            netloc = netloc[4:]
        path = parsed.path.rstrip('/') or '/'
        return urlunparse((parsed.scheme.lower(), netloc, path, '', parsed.query, ''))

    async def _find_by_source_url(self, kb_id: str, url: str) -> Optional[KnowledgeDocument]:
        normalized = self._normalize_url(url)
        result = await self._db.execute(
            select(KnowledgeDocument).where(
                KnowledgeDocument.knowledge_base_id == kb_id,
                KnowledgeDocument.is_deleted == False,
                KnowledgeDocument.source_type == 'web',
            )
        )
        for doc in result.scalars().all():
            meta = doc.source_meta or {}
            stored = meta.get('source_url')
            if stored and self._normalize_url(stored) == normalized:
                return doc
        return None
