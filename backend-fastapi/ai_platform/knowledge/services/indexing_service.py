"""
文档索引服务

负责文档处理管道：文本提取 → 分块 → 向量化 → 入库
分段数据存入业务数据库，向量数据存入 Qdrant 向量数据库
"""
import hashlib
import logging
import math
from datetime import datetime
from typing import List, Optional, Tuple

from sqlalchemy import select, func, delete
from sqlalchemy.ext.asyncio import AsyncSession

from ai_platform.knowledge.models import KnowledgeBase, KnowledgeDocument, KnowledgeParagraph, KnowledgeSegment
from ai_platform.knowledge.chunking import get_chunker, hierarchical_chunk, should_use_hierarchical
from ai_platform.knowledge.chunking.base import ChunkResult
from ai_platform.knowledge.chunking.hierarchical import ParagraphResult, flatten_to_segments
from ai_platform.knowledge.chunking.text_to_chunk import text_to_chunk
from ai_platform.knowledge.parsing import DocumentParseService, ImportMode, ParseResult
from ai_platform.knowledge.parsing.types import ParagraphDraft, ParsedDocument
from ai_platform.knowledge.schemas.document_schema import BatchCreateDocumentInput
from ai_platform.knowledge.services.embedding_service import EmbeddingService
from ai_platform.knowledge.vector_store import get_vector_store, VectorPoint

logger = logging.getLogger(__name__)

# 向量化批次大小
EMBEDDING_BATCH_SIZE = 50


class IndexingService:
    """
    文档索引服务
    
    处理管道：
    1. 从文件管理系统提取文本内容
    2. 按知识库配置的策略分块
    3. 调用 Embedding 模型向量化
    4. 将分段写入业务数据库，向量写入 Qdrant
    """

    def __init__(self, db: AsyncSession):
        self._db = db
        self._embedding_service = EmbeddingService(db)
        self._vector_store = get_vector_store()

    async def index_document(
        self,
        knowledge_base_id: str,
        document_id: str,
    ) -> Tuple[int, int]:
        """
        索引单个文档
        
        Args:
            knowledge_base_id: 知识库 ID
            document_id: 文档 ID
            
        Returns:
            (segment_count, token_count) 分段数和 Token 数
        """
        # 1. 获取知识库配置
        kb_result = await self._db.execute(
            select(KnowledgeBase).where(
                KnowledgeBase.id == knowledge_base_id,
                KnowledgeBase.is_deleted == False
            )
        )
        kb = kb_result.scalar_one_or_none()
        if not kb:
            raise ValueError(f'知识库不存在: {knowledge_base_id}')

        is_economy = (kb.indexing_technique == 'economy')
        if not is_economy and not kb.embedding_model_id:
            raise ValueError('知识库未配置 Embedding 模型')

        # 2. 获取文档
        doc_result = await self._db.execute(
            select(KnowledgeDocument).where(
                KnowledgeDocument.id == document_id,
                KnowledgeDocument.is_deleted == False
            )
        )
        doc = doc_result.scalar_one_or_none()
        if not doc:
            raise ValueError(f'文档不存在: {document_id}')

        # 更新状态为 indexing
        doc.status = 'indexing'
        doc.indexing_started_at = datetime.now()
        doc.error_message = None
        await self._db.commit()

        try:
            from ai_platform.knowledge.services.indexing_progress_service import IndexingProgressService

            # 3. 解析文档
            await IndexingProgressService.publish(
                knowledge_base_id, document_id, step='extracting', progress=0.1,
                message='正在解析文件内容...', document_name=doc.name,
            )
            source_type = getattr(doc, 'source_type', None) or 'file'
            if source_type == 'web' and not doc.file_id:
                return await self._reindex_web_document(
                    knowledge_base_id, document_id, kb, doc,
                )
            import_mode = ImportMode.QA if source_type == 'qa' else (
                ImportMode.TABLE if source_type == 'table' else ImportMode.DOCUMENT
            )
            parse_result = await self._parse_document(
                doc.file_id,
                import_mode=import_mode,
                paragraph_size=kb.paragraph_size or 4096,
            )
            if parse_result.is_empty:
                raise ValueError('文档内容为空，无法索引')

            from ai_platform.knowledge.services.cleaning_service import CleaningService
            parse_result = self._clean_parse_result(parse_result, kb.process_rules)
            if parse_result.is_empty:
                raise ValueError('文档内容为空，无法索引')
            text_content = parse_result.primary_markdown()

            # 3.5 预处理/清洗（已应用于 parse_result，此处仅更新进度）
            await IndexingProgressService.publish(
                knowledge_base_id, document_id, step='cleaning', progress=0.2,
                message='正在预处理/清洗文本...', document_name=doc.name,
            )

            # 计算内容哈希（用于去重）
            content_hash = hashlib.md5(text_content.encode('utf-8')).hexdigest()
            doc.content_hash = content_hash

            # 4. 分块
            await IndexingProgressService.publish(
                knowledge_base_id, document_id, step='chunking', progress=0.3,
                message='正在分块...', document_name=doc.name,
            )
            chunk_strategy = kb.chunk_strategy or 'recursive'
            chunk_size = kb.chunk_size or 500
            chunk_overlap = kb.chunk_overlap or 50
            paragraph_size = kb.paragraph_size or 4096
            chunk_kwargs = {}

            # Q&A 模式需要 LLM 调用函数
            if chunk_strategy == 'qa':
                chunk_kwargs['llm_caller'] = self._create_llm_caller(kb)

            doc_metadata = {
                'document_id': document_id,
                'document_name': doc.name,
                'file_type': doc.file_type,
            }

            use_hierarchical = should_use_hierarchical(chunk_strategy, paragraph_size, chunk_size)
            index_items = []

            has_parser_paragraphs = any(
                parsed_doc.paragraphs for parsed_doc in parse_result.documents
            )

            if source_type in ('qa', 'table') or (
                has_parser_paragraphs and chunk_strategy != 'qa'
            ):
                index_items = self._build_index_items_from_parse_result(
                    parse_result,
                    source_type=source_type,
                    chunk_size=chunk_size,
                    doc_metadata=doc_metadata,
                )
            elif use_hierarchical:
                paragraph_groups = hierarchical_chunk(
                    text_content,
                    strategy=chunk_strategy,
                    paragraph_size=paragraph_size,
                    chunk_size=chunk_size,
                    chunk_overlap=chunk_overlap,
                    separator=kb.separator,
                    metadata=doc_metadata,
                )
                if not paragraph_groups:
                    raise ValueError('文档分块结果为空')
                for paragraph in paragraph_groups:
                    for segment in paragraph.segments:
                        index_items.append({
                            'paragraph': paragraph,
                            'chunk': segment,
                            'item_index': len(index_items),
                        })
            else:
                chunker = get_chunker(
                    strategy=chunk_strategy,
                    chunk_size=chunk_size,
                    chunk_overlap=chunk_overlap,
                    separator=kb.separator,
                    **chunk_kwargs,
                )
                if chunk_strategy == 'qa' and hasattr(chunker, 'chunk_async'):
                    chunks = await chunker.chunk_async(text_content, metadata=doc_metadata)
                else:
                    chunks = chunker.chunk(text_content, metadata=doc_metadata)
                if not chunks:
                    raise ValueError('文档分块结果为空')
                for chunk in chunks:
                    index_items.append({
                        'paragraph': None,
                        'chunk': chunk,
                        'item_index': len(index_items),
                    })

            if not index_items:
                raise ValueError('文档分块结果为空')

            # 5. 删除旧的分段与逻辑段（重新索引场景）
            await self._delete_document_segments(document_id, knowledge_base_id)

            segment_count, total_token_count = await self._persist_index_items(
                knowledge_base_id, document_id, doc, kb, index_items,
            )
            source_meta = getattr(doc, 'source_meta', None) or {}
            if isinstance(source_meta, dict) and source_meta.get('index_mode') == 'confirmed':
                updated_meta = dict(source_meta)
                updated_meta.pop('index_mode', None)
                doc.source_meta = updated_meta or None
                await self._db.commit()
            return segment_count, total_token_count

        except Exception as e:
            logger.exception(f'文档索引失败: {e}')
            doc.status = 'failed'
            doc.error_message = str(e)[:500]
            await self._db.commit()
            await IndexingProgressService.publish(
                knowledge_base_id, document_id, step='failed', progress=0.0,
                message='索引失败', document_name=doc.name,
                error=str(e)[:200],
            )
            raise

    async def reindex_document(self, knowledge_base_id: str, document_id: str) -> Tuple[int, int]:
        """重新索引文档（删除旧分段后重新处理）"""
        return await self.index_document(knowledge_base_id, document_id)

    async def reindex_confirmed_document(self, knowledge_base_id: str, document_id: str) -> Tuple[int, int]:
        """确认分段文档仅重新向量化与全文同步，不重新解析源文件"""
        from ai_platform.knowledge.services.indexing_progress_service import IndexingProgressService

        kb_result = await self._db.execute(
            select(KnowledgeBase).where(
                KnowledgeBase.id == knowledge_base_id,
                KnowledgeBase.is_deleted == False,
            )
        )
        kb = kb_result.scalar_one_or_none()
        if not kb:
            raise ValueError(f'知识库不存在: {knowledge_base_id}')

        doc_result = await self._db.execute(
            select(KnowledgeDocument).where(
                KnowledgeDocument.id == document_id,
                KnowledgeDocument.is_deleted == False,
            )
        )
        doc = doc_result.scalar_one_or_none()
        if not doc:
            raise ValueError(f'文档不存在: {document_id}')

        doc.status = 'indexing'
        doc.indexing_started_at = datetime.now()
        doc.error_message = None
        await self._db.commit()

        try:
            seg_result = await self._db.execute(
                select(KnowledgeSegment).where(
                    KnowledgeSegment.document_id == document_id,
                    KnowledgeSegment.is_deleted == False,
                ).order_by(KnowledgeSegment.position)
            )
            segments = seg_result.scalars().all()
            if not segments:
                raise ValueError('文档没有可重新索引的分段')

            await IndexingProgressService.publish(
                knowledge_base_id, document_id, step='vectorizing', progress=0.2,
                message='正在重新向量化已确认分段...', document_name=doc.name,
            )

            is_economy = (kb.indexing_technique == 'economy')
            total_token_count = 0
            from ai_platform.knowledge.services.fulltext_sync_service import sync_segments

            if is_economy or not kb.embedding_model_id:
                for segment in segments:
                    segment.embedding_status = 'skipped'
                    total_token_count += segment.token_count or 0
                await self._db.commit()
                await sync_segments(segments)
            else:
                for segment in segments:
                    total_token_count += segment.token_count or 0
                    await self.index_segment(knowledge_base_id, str(segment.id))

            doc.status = 'completed'
            doc.segment_count = len(segments)
            doc.paragraph_count = len({
                seg.paragraph_id for seg in segments if seg.paragraph_id
            }) or len(segments)
            doc.token_count = total_token_count
            doc.indexing_completed_at = datetime.now()
            await self._db.commit()

            await IndexingProgressService.publish(
                knowledge_base_id, document_id, step='completed', progress=1.0,
                message=f'重新向量化完成: {len(segments)} 个检索块',
                document_name=doc.name,
            )
            return len(segments), total_token_count
        except Exception as e:
            logger.exception(f'确认分段重新向量化失败: {e}')
            doc.status = 'failed'
            doc.error_message = str(e)[:500]
            await self._db.commit()
            await IndexingProgressService.publish(
                knowledge_base_id, document_id, step='failed', progress=0.0,
                message='重新向量化失败', document_name=doc.name,
                error=str(e)[:200],
            )
            raise

    async def create_and_index_from_confirmed(
        self,
        knowledge_base_id: str,
        doc_input: BatchCreateDocumentInput,
    ) -> Tuple[KnowledgeDocument, int, int]:
        """从用户确认的分段数据创建文档并索引，不重新解析源文件"""
        from ai_platform.knowledge.services.document_service import DocumentService
        from ai_platform.knowledge.services.indexing_progress_service import IndexingProgressService

        kb_result = await self._db.execute(
            select(KnowledgeBase).where(
                KnowledgeBase.id == knowledge_base_id,
                KnowledgeBase.is_deleted == False,
            )
        )
        kb = kb_result.scalar_one_or_none()
        if not kb:
            raise ValueError('知识库不存在')

        is_economy = (kb.indexing_technique == 'economy')
        if not is_economy and not kb.embedding_model_id:
            raise ValueError('知识库未配置 Embedding 模型')

        index_options = doc_input.index_options
        process_rules = (
            index_options.process_rules if index_options and index_options.process_rules is not None
            else kb.process_rules
        )
        chunk_size = (index_options.chunk_size if index_options else None) or kb.chunk_size or 500
        source_type = doc_input.source_type or 'file'

        source_meta = {
            'index_mode': 'confirmed',
            'index_options': index_options.model_dump() if index_options else None,
            'source_file_id': doc_input.source_file_id,
        }

        doc = await DocumentService(self._db).add_confirmed_document(
            knowledge_base_id,
            doc_input.name,
            file_id=doc_input.source_file_id,
            source_type=source_type,
            source_meta=source_meta,
        )
        doc.indexing_started_at = datetime.now()
        await self._db.commit()

        try:
            await IndexingProgressService.publish(
                knowledge_base_id, doc.id, step='chunking', progress=0.2,
                message='正在写入确认分段...', document_name=doc.name,
            )

            doc_metadata = {
                'document_id': doc.id,
                'document_name': doc.name,
                'file_type': doc.file_type,
                'index_mode': 'confirmed',
            }

            if doc_input.mode == 'segments':
                index_items = self._build_index_items_from_confirmed_segments(
                    doc_input.segments or [],
                    source_type=source_type,
                    doc_metadata=doc_metadata,
                    process_rules=process_rules,
                )
            else:
                index_items = self._build_index_items_from_confirmed_paragraphs(
                    doc_input.paragraphs or [],
                    source_type=source_type,
                    chunk_size=chunk_size,
                    doc_metadata=doc_metadata,
                    process_rules=process_rules,
                )

            if not index_items:
                raise ValueError('确认分段为空')

            segment_count, total_token_count = await self._persist_index_items(
                knowledge_base_id, doc.id, doc, kb, index_items,
            )
            return doc, segment_count, total_token_count
        except Exception as e:
            logger.exception(f'确认分段入库失败: {e}')
            await self._delete_document_segments(doc.id, knowledge_base_id)
            doc.status = 'failed'
            doc.error_message = str(e)[:500]
            await self._db.commit()
            try:
                await IndexingProgressService.publish(
                    knowledge_base_id, doc.id, step='failed', progress=0.0,
                    message='确认分段入库失败', document_name=doc.name,
                    error=str(e)[:200],
                )
            except Exception:
                logger.warning('确认分段入库失败进度推送异常', exc_info=True)
            raise ValueError(str(e)) from e

    def _clean_confirmed_text(self, text: str, process_rules: Optional[dict]) -> str:
        if not text or process_rules is None:
            return text or ''
        from ai_platform.knowledge.services.cleaning_service import CleaningService
        rules = CleaningService.normalize_rules(process_rules)
        return CleaningService.clean(text, rules)

    def _build_index_items_from_confirmed_segments(
        self,
        segments: list,
        *,
        source_type: str,
        doc_metadata: dict,
        process_rules: Optional[dict],
    ) -> list:
        from collections import defaultdict

        groups: dict = defaultdict(list)
        for idx, seg in enumerate(segments):
            pos = seg.paragraph_position if seg.paragraph_position is not None else idx
            groups[pos].append((idx, seg))

        index_items = []
        item_index = 0
        for para_pos in sorted(groups.keys()):
            group_segs = sorted(groups[para_pos], key=lambda x: x[0])
            first_seg = group_segs[0][1]
            para_title = first_seg.paragraph_title
            para_content = '\n'.join(
                self._clean_confirmed_text(s.content, process_rules) for _, s in group_segs
            )
            paragraph = ParagraphResult(
                content=para_content,
                position=para_pos,
                title=para_title,
                metadata={**doc_metadata},
                segments=[],
            )
            for _, seg in group_segs:
                content = self._clean_confirmed_text(seg.content, process_rules)
                if not content.strip():
                    continue
                answer = (
                    self._clean_confirmed_text(seg.answer, process_rules)
                    if seg.answer else None
                )
                meta = {**(seg.metadata or {}), **doc_metadata}
                if seg.paragraph_title:
                    meta['paragraph_title'] = seg.paragraph_title
                if answer:
                    meta['answer'] = answer
                chunk = ChunkResult(
                    content=content,
                    position=len(paragraph.segments),
                    metadata=meta,
                )
                paragraph.segments.append(chunk)
                index_items.append({
                    'paragraph': paragraph,
                    'chunk': chunk,
                    'item_index': item_index,
                })
                item_index += 1
        return index_items

    def _build_index_items_from_confirmed_paragraphs(
        self,
        paragraphs: list,
        *,
        source_type: str,
        chunk_size: int,
        doc_metadata: dict,
        process_rules: Optional[dict],
    ) -> list:
        drafts = []
        for para in paragraphs:
            title = self._clean_confirmed_text(para.title or '', process_rules)
            content = self._clean_confirmed_text(para.content, process_rules)
            problems = None
            if para.problem_list:
                problems = [
                    cleaned
                    for p in para.problem_list
                    if (cleaned := self._clean_confirmed_text(p, process_rules))
                ]
            drafts.append(ParagraphDraft(title=title, content=content, problem_list=problems))

        parse_result = ParseResult(
            documents=[ParsedDocument(name=doc_metadata.get('document_name', ''), paragraphs=drafts)],
        )
        return self._build_index_items_from_parse_result(
            parse_result,
            source_type=source_type,
            chunk_size=chunk_size,
            doc_metadata=doc_metadata,
        )

    async def index_segment(
        self,
        knowledge_base_id: str,
        segment_id: str,
    ) -> bool:
        """
        为单个分段生成向量（用于手动添加或更新分段后）
        全文索引与向量化解耦：无论向量化是否成功，都会同步 Elasticsearch。
        """
        kb_result = await self._db.execute(
            select(KnowledgeBase).where(
                KnowledgeBase.id == knowledge_base_id,
                KnowledgeBase.is_deleted == False
            )
        )
        kb = kb_result.scalar_one_or_none()

        seg_result = await self._db.execute(
            select(KnowledgeSegment).where(
                KnowledgeSegment.id == segment_id,
                KnowledgeSegment.is_deleted == False
            )
        )
        segment = seg_result.scalar_one_or_none()
        if not segment:
            return False

        from ai_platform.knowledge.services.fulltext_sync_service import sync_segment
        await sync_segment(segment)

        if not kb:
            await self._db.commit()
            return True

        is_economy = getattr(kb, 'indexing_technique', 'high_quality') == 'economy'
        if is_economy or not kb.embedding_model_id:
            segment.embedding_status = 'skipped'
            await self._db.commit()
            return True

        try:
            embedding = await self._embedding_service.embed_text(
                model_id=kb.embedding_model_id,
                text=segment.content,
                dimensions=kb.embedding_dimensions if kb.embedding_dimensions else None,
            )

            vector_size = kb.embedding_dimensions or 1536
            await self._vector_store.ensure_collection(knowledge_base_id, vector_size)

            await self._vector_store.upsert(knowledge_base_id, [VectorPoint(
                id=str(segment_id),
                vector=embedding,
                payload={
                    'document_id': str(segment.document_id),
                    'knowledge_base_id': knowledge_base_id,
                    'position': segment.position or 0,
                    'paragraph_id': str(segment.paragraph_id) if segment.paragraph_id else None,
                },
            )])

            segment.embedding_status = 'completed'
            await self._db.commit()
            return True

        except Exception as e:
            logger.error(f'分段向量化失败: {e}')
            segment.embedding_status = 'failed'
            await self._db.commit()
            return False

    async def index_from_parse_result(
        self,
        knowledge_base_id: str,
        document_id: str,
        parse_result: ParseResult,
        *,
        source_type: str = 'file',
    ) -> Tuple[int, int]:
        """从解析结果直接索引（Web 同步等场景）"""
        kb_result = await self._db.execute(
            select(KnowledgeBase).where(
                KnowledgeBase.id == knowledge_base_id,
                KnowledgeBase.is_deleted == False,
            )
        )
        kb = kb_result.scalar_one_or_none()
        if not kb:
            raise ValueError(f'知识库不存在: {knowledge_base_id}')

        doc_result = await self._db.execute(
            select(KnowledgeDocument).where(
                KnowledgeDocument.id == document_id,
                KnowledgeDocument.is_deleted == False,
            )
        )
        doc = doc_result.scalar_one_or_none()
        if not doc:
            raise ValueError(f'文档不存在: {document_id}')

        doc.status = 'indexing'
        doc.indexing_started_at = datetime.now()
        doc.error_message = None
        await self._db.commit()

        from ai_platform.knowledge.services.indexing_progress_service import IndexingProgressService

        try:
            if parse_result.is_empty:
                raise ValueError('文档内容为空，无法索引')

            parse_result = self._clean_parse_result(parse_result, kb.process_rules)
            if parse_result.is_empty:
                raise ValueError('文档内容为空，无法索引')
            text_content = parse_result.primary_markdown()
            doc.content_hash = hashlib.md5(text_content.encode('utf-8')).hexdigest()

            chunk_size = kb.chunk_size or 500
            doc_metadata = {
                'document_id': document_id,
                'document_name': doc.name,
                'file_type': doc.file_type,
            }
            index_items = self._build_index_items_from_parse_result(
                parse_result,
                source_type=source_type,
                chunk_size=chunk_size,
                doc_metadata=doc_metadata,
            )
            if not index_items:
                raise ValueError('文档分块结果为空')

            await self._delete_document_segments(document_id, knowledge_base_id)
            segment_count, total_token_count = await self._persist_index_items(
                knowledge_base_id, document_id, doc, kb, index_items,
            )
            return segment_count, total_token_count
        except Exception as e:
            logger.exception(f'文档索引失败: {e}')
            doc.status = 'failed'
            doc.error_message = str(e)[:500]
            await self._db.commit()
            await IndexingProgressService.publish(
                knowledge_base_id, document_id, step='failed', progress=0.0,
                message='索引失败', document_name=doc.name, error=str(e)[:200],
            )
            raise

    async def _reindex_web_document(
        self,
        knowledge_base_id: str,
        document_id: str,
        kb: KnowledgeBase,
        doc: KnowledgeDocument,
    ) -> Tuple[int, int]:
        """Web 文档重新抓取并索引"""
        meta = doc.source_meta or {}
        url = meta.get('source_url')
        if not url:
            raise ValueError('Web 文档缺少 source_url，无法重新索引')

        from ai_platform.knowledge.parsing.web.crawler import get_web_crawler
        from ai_platform.knowledge.parsing.service import DocumentParseService
        from sqlalchemy.orm.attributes import flag_modified

        crawler = get_web_crawler()
        parser = DocumentParseService(self._db)
        html, final_url = await crawler.fetch_page(url)
        parse_result = await parser.parse_web_content(
            html,
            name=doc.name,
            source_url=final_url,
            selector=meta.get('selector', ''),
            limit=kb.paragraph_size or 4096,
        )
        if doc.source_meta is None:
            doc.source_meta = {}
        doc.source_meta.update({
            'source_url': final_url,
            'selector': meta.get('selector', ''),
        })
        flag_modified(doc, 'source_meta')
        await self._db.commit()

        return await self.index_from_parse_result(
            knowledge_base_id, document_id, parse_result, source_type='web',
        )

    @staticmethod
    def _clean_parse_result(
        parse_result: ParseResult,
        process_rules: Optional[dict],
    ) -> ParseResult:
        """对解析结果各字段应用与 flat 路径一致的预处理规则"""
        if process_rules is None:
            return parse_result
        from ai_platform.knowledge.services.cleaning_service import CleaningService
        rules = CleaningService.normalize_rules(process_rules)

        for parsed_doc in parse_result.documents:
            if parsed_doc.markdown_text:
                parsed_doc.markdown_text = CleaningService.clean(
                    parsed_doc.markdown_text, rules,
                )
            for para in parsed_doc.paragraphs:
                if para.title:
                    para.title = CleaningService.clean(para.title, rules)
                if para.content:
                    para.content = CleaningService.clean(para.content, rules)
                if para.problem_list:
                    para.problem_list = [
                        cleaned
                        for p in para.problem_list
                        if (cleaned := CleaningService.clean(p, rules))
                    ]
        return parse_result

    async def build_chunk_preview(
        self,
        parse_result: ParseResult,
        kb: KnowledgeBase,
        *,
        source_type: str = 'file',
        chunk_strategy: Optional[str] = None,
        chunk_size: Optional[int] = None,
        chunk_overlap: Optional[int] = None,
        paragraph_size: Optional[int] = None,
        separator: Optional[str] = None,
        process_rules: Optional[dict] = None,
    ) -> Tuple[list, int]:
        """构建分块预览（与 index_document 分块路径一致）"""
        rules = process_rules if process_rules is not None else kb.process_rules
        parse_result = self._clean_parse_result(parse_result, rules)
        text_content = parse_result.primary_markdown()
        if not text_content or not text_content.strip():
            return [], 0

        strategy = chunk_strategy or kb.chunk_strategy or 'recursive'
        c_size = chunk_size or kb.chunk_size or 500
        c_overlap = chunk_overlap if chunk_overlap is not None else (kb.chunk_overlap or 50)
        p_size = paragraph_size or kb.paragraph_size or 4096
        sep = separator if separator is not None else kb.separator

        chunk_kwargs = {}
        if strategy == 'qa':
            chunk_kwargs['llm_caller'] = self._create_llm_caller(kb)

        doc_metadata: dict = {}
        use_hierarchical = should_use_hierarchical(strategy, p_size, c_size)
        index_items: list = []

        has_parser_paragraphs = any(
            parsed_doc.paragraphs for parsed_doc in parse_result.documents
        )

        if source_type in ('qa', 'table') or (
            has_parser_paragraphs and strategy != 'qa'
        ):
            index_items = self._build_index_items_from_parse_result(
                parse_result,
                source_type=source_type,
                chunk_size=c_size,
                doc_metadata=doc_metadata,
            )
        elif use_hierarchical:
            paragraph_groups = hierarchical_chunk(
                text_content,
                strategy=strategy,
                paragraph_size=p_size,
                chunk_size=c_size,
                chunk_overlap=c_overlap,
                separator=sep,
                metadata=doc_metadata,
            )
            for paragraph in paragraph_groups:
                for segment in paragraph.segments:
                    index_items.append({
                        'paragraph': paragraph,
                        'chunk': segment,
                        'item_index': len(index_items),
                    })
        else:
            chunker = get_chunker(
                strategy=strategy,
                chunk_size=c_size,
                chunk_overlap=c_overlap,
                separator=sep,
                **chunk_kwargs,
            )
            if strategy == 'qa' and hasattr(chunker, 'chunk_async'):
                chunks = await chunker.chunk_async(text_content, metadata=doc_metadata)
            else:
                chunks = chunker.chunk(text_content, metadata=doc_metadata)
            for chunk in chunks:
                index_items.append({
                    'paragraph': None,
                    'chunk': chunk,
                    'item_index': len(index_items),
                })

        return self._index_items_to_preview(index_items)

    @staticmethod
    def _index_items_to_preview(index_items: list) -> Tuple[list, int]:
        preview_items = []
        paragraph_positions = set()
        for i, item in enumerate(index_items):
            chunk = item['chunk']
            para = item.get('paragraph')
            meta = chunk.metadata or {}
            if para is not None:
                paragraph_positions.add(para.position)
            preview_items.append({
                'position': i,
                'content': chunk.content,
                'char_count': len(chunk.content),
                'token_count': max(1, int(len(chunk.content) / 1.5)),
                'word_count': len(chunk.content.split()),
                'answer': meta.get('answer'),
                'metadata': meta or None,
                'paragraph_position': para.position if para else meta.get('paragraph_position'),
                'paragraph_title': meta.get('paragraph_title') or (para.title if para else None),
                'paragraph_preview': (
                    (para.content[:200] if para and para.content else None)
                    or meta.get('paragraph_preview')
                ),
                'title': para.title if para else meta.get('title'),
            })
        paragraph_count = len(paragraph_positions) if paragraph_positions else len(preview_items)
        return preview_items, paragraph_count

    async def _parse_document(
        self,
        file_id: str,
        *,
        import_mode: ImportMode = ImportMode.DOCUMENT,
        paragraph_size: int = 4096,
    ) -> ParseResult:
        parser = DocumentParseService(self._db)
        return await parser.parse_file_by_id(
            file_id,
            import_mode=import_mode,
            limit=paragraph_size,
            enable_ocr=(import_mode == ImportMode.DOCUMENT),
            paragraph_size=paragraph_size,
        )

    def _build_index_items_from_parse_result(
        self,
        parse_result: ParseResult,
        *,
        source_type: str,
        chunk_size: int,
        doc_metadata: dict,
    ) -> list:
        index_items = []
        item_index = 0
        for parsed_doc in parse_result.documents:
            for pos, draft in enumerate(parsed_doc.paragraphs):
                if source_type == 'qa':
                    if (
                        not (draft.content or '').strip()
                        and not draft.problem_list
                        and not (draft.title or '').strip()
                    ):
                        continue
                    index_items.extend(
                        self._qa_draft_to_items(draft, pos, doc_metadata, item_index)
                    )
                    item_index = len(index_items)
                    continue
                if not (draft.content or '').strip() and not (draft.title or '').strip():
                    continue
                paragraph = ParagraphResult(
                    content=self._draft_full_content(draft),
                    position=pos,
                    title=draft.title or None,
                    metadata={**doc_metadata, **(draft.extra_metadata or {})},
                    segments=[],
                )
                if source_type == 'table':
                    segment_texts = [draft.content]
                else:
                    chunk_source = self._draft_full_content(draft)
                    segment_texts = text_to_chunk(chunk_source, chunk_size=chunk_size)
                for seg_idx, seg_text in enumerate(segment_texts):
                    paragraph.segments.append(ChunkResult(
                        content=seg_text,
                        position=seg_idx,
                        metadata={
                            **paragraph.metadata,
                            'paragraph_title': draft.title,
                            'chunk_mode': source_type,
                        },
                    ))
                for segment in paragraph.segments:
                    index_items.append({
                        'paragraph': paragraph,
                        'chunk': segment,
                        'item_index': item_index,
                    })
                    item_index += 1
        return index_items

    @staticmethod
    def _draft_full_content(draft: ParagraphDraft) -> str:
        if draft.title:
            return f'{draft.title}\n{draft.content}'.strip()
        return draft.content

    def _qa_draft_to_items(self, draft: ParagraphDraft, pos: int, doc_metadata: dict, start_index: int) -> list:
        items = []
        answer = draft.content
        problems = [str(p).strip() for p in (draft.problem_list or []) if str(p).strip()]
        if not problems and draft.title:
            problems = [draft.title.strip()]
        if not problems and (draft.content or '').strip():
            problems = [draft.content[:500]]
        if not problems:
            return []
        paragraph = ParagraphResult(
            content=answer,
            position=pos,
            title=draft.title or None,
            metadata={**doc_metadata, 'chunk_mode': 'qa', 'problem_list': problems},
            segments=[],
        )
        for seg_idx, problem in enumerate(problems):
            chunk = ChunkResult(
                content=problem,
                position=seg_idx,
                metadata={
                    **doc_metadata,
                    'answer': answer,
                    'chunk_mode': 'qa',
                    'title': draft.title,
                },
            )
            paragraph.segments.append(chunk)
            items.append({
                'paragraph': paragraph,
                'chunk': chunk,
                'item_index': start_index + seg_idx,
            })
        return items

    async def _persist_index_items(
        self,
        knowledge_base_id: str,
        document_id: str,
        doc: KnowledgeDocument,
        kb: KnowledgeBase,
        index_items: list,
    ) -> Tuple[int, int]:
        from ai_platform.knowledge.services.indexing_progress_service import IndexingProgressService
        from ai_platform.knowledge.services.term_service import TermService

        is_economy = (kb.indexing_technique == 'economy')
        if not is_economy and not kb.embedding_model_id:
            raise ValueError('知识库未配置 Embedding 模型')
        termbase = await TermService(self._db).get_term_contents(knowledge_base_id)

        if not is_economy:
            try:
                real_dim = await self._embedding_service.get_embedding_dimensions(kb.embedding_model_id)
                if real_dim != kb.embedding_dimensions:
                    kb.embedding_dimensions = real_dim
                    await self._db.commit()
            except Exception as e:
                logger.warning(f'自动检测 embedding 维度失败: {e}')
            vector_size = kb.embedding_dimensions or 1536
            await self._vector_store.ensure_collection(knowledge_base_id, vector_size)

        segment_count = 0
        total_token_count = 0
        total_char_count = 0
        failed_embedding_count = 0
        paragraph_cache: dict = {}
        total_batches = math.ceil(len(index_items) / EMBEDDING_BATCH_SIZE)

        for batch_idx in range(total_batches):
            start = batch_idx * EMBEDDING_BATCH_SIZE
            end = min(start + EMBEDDING_BATCH_SIZE, len(index_items))
            batch_items = index_items[start:end]
            batch_chunks = [item['chunk'] for item in batch_items]

            if is_economy:
                embeddings = [None] * len(batch_chunks)
            else:
                batch_texts = [c.content for c in batch_chunks]
                try:
                    embeddings = await self._embedding_service.embed_texts(
                        model_id=kb.embedding_model_id,
                        texts=batch_texts,
                        dimensions=kb.embedding_dimensions if kb.embedding_dimensions else None,
                    )
                except Exception as e:
                    logger.error(f'向量化批次失败: {e}')
                    embeddings = [None] * len(batch_texts)
                    failed_embedding_count += len(batch_texts)

            vector_points = []
            batch_segments = []
            for i, item in enumerate(batch_items):
                chunk = item['chunk']
                embedding = embeddings[i] if i < len(embeddings) else None
                char_count = len(chunk.content)
                token_count = self._estimate_tokens(chunk.content)
                word_count = self._count_words(chunk.content)

                from ai_platform.knowledge.services.keyword_service import build_keyword_source_text
                keyword_source = build_keyword_source_text(chunk.content, chunk.metadata.get('answer'))
                keywords = self._extract_keywords(keyword_source, termbase=termbase)

                emb_status = 'skipped' if is_economy else ('completed' if embedding else 'failed')
                paragraph_id = await self._ensure_paragraph_for_item(
                    item=item,
                    knowledge_base_id=knowledge_base_id,
                    document_id=document_id,
                    paragraph_cache=paragraph_cache,
                )
                segment = KnowledgeSegment(
                    knowledge_base_id=knowledge_base_id,
                    document_id=document_id,
                    paragraph_id=paragraph_id,
                    position=start + i,
                    content=chunk.content,
                    answer=chunk.metadata.get('answer'),
                    token_count=token_count,
                    char_count=char_count,
                    word_count=word_count,
                    page_number=chunk.metadata.get('page_number'),
                    keywords=keywords,
                    extra_metadata=chunk.metadata,
                    embedding_status=emb_status,
                    enabled=True,
                )
                self._db.add(segment)
                await self._db.flush()
                batch_segments.append(segment)

                if embedding and not is_economy:
                    vector_points.append(VectorPoint(
                        id=str(segment.id),
                        vector=embedding,
                        payload={
                            'document_id': document_id,
                            'knowledge_base_id': knowledge_base_id,
                            'position': start + i,
                            'paragraph_id': paragraph_id,
                        },
                    ))
                segment_count += 1
                total_token_count += token_count
                total_char_count += char_count

            await self._finalize_paragraph_segment_counts(paragraph_cache)
            await self._db.commit()

            if vector_points:
                await self._vector_store.upsert(knowledge_base_id, vector_points)

            from ai_platform.knowledge.services.fulltext_sync_service import sync_segments
            await sync_segments(batch_segments)

            await IndexingProgressService.publish(
                knowledge_base_id, document_id, step='vectorizing',
                progress=0.3 + 0.6 * (end / len(index_items)),
                message=f'索引中 {end}/{len(index_items)}',
                document_name=doc.name,
            )

        paragraph_count = len(paragraph_cache)
        if not is_economy and failed_embedding_count > 0:
            if failed_embedding_count >= segment_count:
                doc.status = 'failed'
                doc.error_message = f'所有 {segment_count} 个分段向量化失败'
            else:
                doc.status = 'completed'
                doc.error_message = f'{failed_embedding_count}/{segment_count} 个分段向量化失败'
        else:
            doc.status = 'completed'
        doc.segment_count = segment_count
        doc.paragraph_count = paragraph_count
        doc.token_count = total_token_count
        doc.char_count = total_char_count
        doc.indexing_completed_at = datetime.now()
        await self._update_kb_stats(knowledge_base_id)
        await self._db.commit()

        await IndexingProgressService.publish(
            knowledge_base_id, document_id, step='completed', progress=1.0,
            message=f'索引完成: {paragraph_count} 个逻辑段, {segment_count} 个检索块',
            document_name=doc.name,
        )

        try:
            from ai_platform.knowledge.fulltext_store import get_fulltext_store
            store = get_fulltext_store()
            if hasattr(store, 'refresh_indices'):
                await store.refresh_indices()
        except Exception as e:
            logger.warning(f'刷新 Elasticsearch 索引失败: {e}')

        return segment_count, total_token_count

    async def _extract_text(self, file_id: str) -> str:
        """兼容旧调用：解析并返回 Markdown 文本"""
        result = await self._parse_document(file_id)
        return result.primary_markdown()

    async def _ensure_paragraph_for_item(
        self,
        item: dict,
        knowledge_base_id: str,
        document_id: str,
        paragraph_cache: dict,
    ) -> Optional[str]:
        """为索引项创建或复用逻辑段，返回 paragraph_id"""
        paragraph_data = item.get('paragraph')
        chunk = item['chunk']
        cache_key = paragraph_data.position if paragraph_data else item.get('item_index', chunk.position)

        if cache_key in paragraph_cache:
            return str(paragraph_cache[cache_key].id)

        if paragraph_data:
            content = paragraph_data.content
            title = paragraph_data.title
            metadata = paragraph_data.metadata
            page_number = metadata.get('page_number') if metadata else None
        else:
            answer = chunk.metadata.get('answer')
            content = chunk.content
            if answer:
                content = f'{chunk.content}\n{answer}'
            title = None
            metadata = chunk.metadata
            page_number = chunk.metadata.get('page_number')

        paragraph = KnowledgeParagraph(
            knowledge_base_id=knowledge_base_id,
            document_id=document_id,
            position=paragraph_data.position if paragraph_data else chunk.position,
            title=title,
            content=content,
            token_count=self._estimate_tokens(content),
            char_count=len(content),
            word_count=self._count_words(content),
            page_number=page_number,
            extra_metadata=metadata,
            enabled=True,
            segment_count=0,
        )
        self._db.add(paragraph)
        await self._db.flush()
        paragraph_cache[cache_key] = paragraph
        return str(paragraph.id)

    async def _finalize_paragraph_segment_counts(self, paragraph_cache: dict) -> None:
        """更新逻辑段下属检索块数量"""
        if not paragraph_cache:
            return
        paragraph_ids = [str(item.id) for item in paragraph_cache.values()]
        count_result = await self._db.execute(
            select(
                KnowledgeSegment.paragraph_id,
                func.count(),
            ).where(
                KnowledgeSegment.paragraph_id.in_(paragraph_ids),
                KnowledgeSegment.is_deleted == False,
            ).group_by(KnowledgeSegment.paragraph_id)
        )
        count_map = {str(row[0]): row[1] for row in count_result}
        for paragraph in paragraph_cache.values():
            paragraph.segment_count = count_map.get(str(paragraph.id), paragraph.segment_count or 0)

    async def _delete_document_segments(self, document_id: str, knowledge_base_id: str):
        """删除文档的所有逻辑段与检索块（业务数据库 + Qdrant + Elasticsearch）"""
        from ai_platform.knowledge.services.fulltext_sync_service import delete_by_document

        try:
            await self._vector_store.delete_by_filter(
                knowledge_base_id,
                filter_conditions={'document_id': document_id},
            )
        except Exception as e:
            logger.warning(f'从 Qdrant 删除文档向量失败: {e}')

        await delete_by_document(knowledge_base_id, document_id)

        await self._db.execute(
            delete(KnowledgeSegment).where(
                KnowledgeSegment.document_id == document_id
            )
        )
        await self._db.execute(
            delete(KnowledgeParagraph).where(
                KnowledgeParagraph.document_id == document_id
            )
        )

    async def _update_kb_stats(self, knowledge_base_id: str):
        """更新知识库统计信息"""
        # 文档数
        doc_count_result = await self._db.execute(
            select(func.count()).select_from(KnowledgeDocument).where(
                KnowledgeDocument.knowledge_base_id == knowledge_base_id,
                KnowledgeDocument.is_deleted == False,
            )
        )
        doc_count = doc_count_result.scalar() or 0

        # 分段数、逻辑段数和 Token 数
        seg_stats = await self._db.execute(
            select(
                func.count(),
                func.coalesce(func.sum(KnowledgeSegment.token_count), 0),
                func.coalesce(func.sum(KnowledgeSegment.char_count), 0),
            ).where(
                KnowledgeSegment.knowledge_base_id == knowledge_base_id,
                KnowledgeSegment.is_deleted == False,
            )
        )
        row = seg_stats.one()
        seg_count = row[0] or 0
        total_tokens = row[1] or 0
        total_chars = row[2] or 0

        para_count_result = await self._db.execute(
            select(func.count()).select_from(KnowledgeParagraph).where(
                KnowledgeParagraph.knowledge_base_id == knowledge_base_id,
                KnowledgeParagraph.is_deleted == False,
            )
        )
        para_count = para_count_result.scalar() or 0

        # 更新知识库
        kb_result = await self._db.execute(
            select(KnowledgeBase).where(KnowledgeBase.id == knowledge_base_id)
        )
        kb = kb_result.scalar_one_or_none()
        if kb:
            kb.document_count = doc_count
            kb.segment_count = seg_count
            kb.paragraph_count = para_count
            kb.total_token_count = total_tokens
            kb.total_char_count = total_chars

    async def _update_document_stats(self, document_id: str) -> None:
        """更新文档统计信息"""
        doc_result = await self._db.execute(
            select(KnowledgeDocument).where(
                KnowledgeDocument.id == document_id,
                KnowledgeDocument.is_deleted == False,
            )
        )
        doc = doc_result.scalar_one_or_none()
        if not doc:
            return

        seg_stats = await self._db.execute(
            select(
                func.count(),
                func.coalesce(func.sum(KnowledgeSegment.token_count), 0),
                func.coalesce(func.sum(KnowledgeSegment.char_count), 0),
            ).where(
                KnowledgeSegment.document_id == document_id,
                KnowledgeSegment.is_deleted == False,
            )
        )
        seg_row = seg_stats.one()

        para_count_result = await self._db.execute(
            select(func.count()).select_from(KnowledgeParagraph).where(
                KnowledgeParagraph.document_id == document_id,
                KnowledgeParagraph.is_deleted == False,
            )
        )

        doc.segment_count = seg_row[0] or 0
        doc.paragraph_count = para_count_result.scalar() or 0
        doc.token_count = seg_row[1] or 0
        doc.char_count = seg_row[2] or 0

    def _create_llm_caller(self, kb: KnowledgeBase):
        """
        创建 Q&A 分块所需的 LLM 调用函数

        使用知识库所属应用中配置的第一个 chat 类型模型。
        """
        db = self._db

        async def llm_caller(system_prompt: str, user_prompt: str) -> str:
            from ai_platform.services.llm_service import LLMService

            # 查找可用的 chat 模型
            from ai_platform.models import LLMModel
            model_result = await db.execute(
                select(LLMModel).where(
                    LLMModel.model_type == 'chat',
                    LLMModel.is_active == True,
                    LLMModel.is_deleted == False,
                ).limit(1)
            )
            model = model_result.scalar_one_or_none()
            if not model:
                raise ValueError('未找到可用的 chat 模型，无法进行 Q&A 拆分')

            llm_service = LLMService(db)
            messages = []
            if system_prompt:
                messages.append({'role': 'system', 'content': system_prompt})
            messages.append({'role': 'user', 'content': user_prompt})

            response = await llm_service.chat_async(
                model_id=str(model.id),
                messages=messages,
                temperature=0.3,
                max_tokens=4096,
            )
            return response.content or ''

        return llm_caller

    @staticmethod
    def _extract_keywords(
        text: str,
        max_keywords: int = 10,
        termbase: Optional[List[str]] = None,
    ) -> List[str]:
        """从文本中提取关键词（结合术语表 + jieba）"""
        from ai_platform.knowledge.services.keyword_service import extract_keywords
        return extract_keywords(text, termbase=termbase, max_keywords=max_keywords)

    @staticmethod
    def _count_words(text: str) -> int:
        """计算词数（中文按字计算，英文按空格分词）"""
        if not text:
            return 0
        import re
        # 中文字符数
        chinese_chars = len(re.findall(r'[\u4e00-\u9fff]', text))
        # 英文单词数
        english_words = len(re.findall(r'[a-zA-Z]+', text))
        return chinese_chars + english_words

    @staticmethod
    def _estimate_tokens(text: str) -> int:
        """粗略估算文本的 Token 数"""
        if not text:
            return 0
        # 中文约 1 字 = 1.5 token，英文约 4 字符 = 1 token
        # 简单混合估算
        chinese_chars = sum(1 for c in text if '\u4e00' <= c <= '\u9fff')
        other_chars = len(text) - chinese_chars
        return int(chinese_chars * 1.5 + other_chars / 4)
