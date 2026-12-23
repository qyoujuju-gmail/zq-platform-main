"""
检索服务

支持向量检索、全文检索、混合检索（RRF 融合）
向量检索通过 Qdrant 向量数据库实现，全文检索通过业务数据库 SQL 实现
"""
import logging
import time
from typing import List, Optional, Dict, Any

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from ai_platform.knowledge.models import KnowledgeBase, KnowledgeDocument, KnowledgeParagraph, KnowledgeSegment
from ai_platform.knowledge.services.embedding_service import EmbeddingService
from ai_platform.knowledge.schemas.segment_schema import RetrievalResult
from ai_platform.knowledge.vector_store import get_vector_store

logger = logging.getLogger(__name__)

# RRF 融合常数
RRF_K = 60


def resolve_vector_recall_threshold(retrieval_mode: str, score_threshold: float) -> float:
    """向量召回阶段的相似度阈值。

    hybrid 模式在 RRF 融合前不过滤向量候选，避免误杀仅单路命中的相关内容。
    """
    return score_threshold if retrieval_mode == 'vector' else 0.0


def should_filter_by_score_threshold(
    retrieval_mode: str,
    *,
    rerank_enabled: bool,
    rerank_model_id: Optional[str],
) -> bool:
    """是否按 score_threshold 过滤检索结果（Rerank 分支单独处理）。"""
    if rerank_enabled and rerank_model_id:
        return False
    return retrieval_mode in ('vector', 'fulltext')


class RetrievalService:
    """
    检索服务
    
    支持三种检索模式：
    - vector: 纯向量检索（通过 Qdrant）
    - fulltext: 纯全文检索（通过 Elasticsearch）
    - hybrid: 混合检索（向量 + 全文，RRF 融合排序）
    """

    def __init__(self, db: AsyncSession):
        self._db = db
        self._embedding_service = EmbeddingService(db)
        self._vector_store = get_vector_store()

    async def retrieve(
        self,
        query: str,
        knowledge_base_ids: List[str],
        top_k: int = 5,
        score_threshold: float = 0.5,
        retrieval_mode: Optional[str] = None,
        rerank_enabled: Optional[bool] = None,
        rerank_model_id: Optional[str] = None,
        metadata_filter: Optional[Dict[str, Any]] = None,
        exclude_segment_ids: Optional[List[str]] = None,
        exclude_paragraph_ids: Optional[List[str]] = None,
    ) -> List[RetrievalResult]:
        """
        检索知识库
        
        Args:
            query: 查询文本
            knowledge_base_ids: 知识库 ID 列表
            top_k: 返回数量
            score_threshold: 相似度阈值（vector/fulltext 或 hybrid+Rerank 时生效）
            retrieval_mode: 检索模式（不传则使用第一个知识库的配置）
            rerank_enabled: 是否启用重排序（不传则使用知识库配置）
            rerank_model_id: 重排序模型 ID（不传则使用知识库配置）
            metadata_filter: 元数据过滤条件
            exclude_segment_ids: Re-chat 排除的分段 ID
            exclude_paragraph_ids: Re-chat 排除的逻辑段 ID
            
        Returns:
            检索结果列表
        """
        if not query or not knowledge_base_ids:
            return []

        from ai_platform.knowledge.services.rechat_service import filter_retrieval_results

        start_time = time.time()

        # 获取知识库配置
        kb_map = await self._get_knowledge_bases(knowledge_base_ids)
        if not kb_map:
            return []

        first_kb = list(kb_map.values())[0]

        # 经济模式强制使用全文检索
        is_economy = getattr(first_kb, 'indexing_technique', 'high_quality') == 'economy'

        # 确定检索模式
        if is_economy:
            retrieval_mode = 'fulltext'
        elif not retrieval_mode:
            retrieval_mode = first_kb.retrieval_mode or 'hybrid'

        # 确定 rerank 配置（参数优先，否则使用知识库配置；经济模式禁用 rerank）
        if is_economy:
            rerank_enabled = False
        else:
            if rerank_enabled is None:
                rerank_enabled = first_kb.rerank_enabled or False
            if not rerank_model_id:
                rerank_model_id = first_kb.rerank_model_id

        # 获取 embedding 模型（使用第一个知识库的配置）
        embedding_model_id = first_kb.embedding_model_id

        # 如果启用了 rerank，初始检索多取一些候选结果
        candidate_multiplier = 3 if rerank_enabled and rerank_model_id else 2
        exclude_count = len(exclude_segment_ids or []) + len(exclude_paragraph_ids or [])
        candidate_top_k = top_k * candidate_multiplier + min(exclude_count, top_k * 3)
        vector_recall_threshold = resolve_vector_recall_threshold(retrieval_mode, score_threshold)

        results = []

        if retrieval_mode == 'vector':
            results = await self._vector_search(
                query, knowledge_base_ids, embedding_model_id,
                top_k=candidate_top_k, score_threshold=vector_recall_threshold,
                dimensions=first_kb.embedding_dimensions,
                metadata_filter=metadata_filter,
                exclude_segment_ids=exclude_segment_ids,
                exclude_paragraph_ids=exclude_paragraph_ids,
            )
            for r in results:
                r.match_source = 'vector'
        elif retrieval_mode == 'fulltext':
            results = await self._fulltext_search(
                query, knowledge_base_ids, top_k=candidate_top_k,
                metadata_filter=metadata_filter,
                exclude_segment_ids=exclude_segment_ids,
                exclude_paragraph_ids=exclude_paragraph_ids,
            )
            for r in results:
                r.match_source = 'fulltext'
        elif retrieval_mode == 'hybrid':
            # 混合检索：向量 + 全文，RRF 融合
            vector_results = await self._vector_search(
                query, knowledge_base_ids, embedding_model_id,
                top_k=candidate_top_k, score_threshold=vector_recall_threshold,
                dimensions=first_kb.embedding_dimensions,
                metadata_filter=metadata_filter,
                exclude_segment_ids=exclude_segment_ids,
                exclude_paragraph_ids=exclude_paragraph_ids,
            )
            for r in vector_results:
                r.match_source = 'vector'
            fulltext_results = await self._fulltext_search(
                query, knowledge_base_ids, top_k=candidate_top_k,
                metadata_filter=metadata_filter,
                exclude_segment_ids=exclude_segment_ids,
                exclude_paragraph_ids=exclude_paragraph_ids,
            )
            for r in fulltext_results:
                r.match_source = 'fulltext'
            results = self._rrf_merge(vector_results, fulltext_results)

        results = filter_retrieval_results(
            results,
            exclude_segment_ids=exclude_segment_ids,
            exclude_paragraph_ids=exclude_paragraph_ids,
        )

        # 多知识库权重加权
        if len(kb_map) > 1:
            for r in results:
                kb = kb_map.get(r.knowledge_base_id)
                weight = getattr(kb, 'retrieval_weight', 1.0) or 1.0 if kb else 1.0
                if weight != 1.0:
                    r.score = round(r.score * weight, 4)
            results.sort(key=lambda x: x.score, reverse=True)

        # 同一逻辑段只保留最高分检索块（在 rerank / top_k 之前）
        results = self._deduplicate_by_paragraph(results)

        # 填充逻辑段完整内容（Rerank 与 LLM 上下文均优先使用 Paragraph 层）
        await self._fill_parent_content(results)

        # Rerank 重排序
        if rerank_enabled and rerank_model_id and results:
            results = await self._rerank_results(query, results, rerank_model_id, top_k)
            results = [r for r in results if r.score >= score_threshold]
            results = self._deduplicate_by_paragraph(results)

        # 过滤低分结果（hybrid 未开启 Rerank 时仅依赖 top_k，不按 RRF 分过滤）
        if should_filter_by_score_threshold(
            retrieval_mode,
            rerank_enabled=bool(rerank_enabled),
            rerank_model_id=rerank_model_id,
        ):
            results = [r for r in results if r.score >= score_threshold]

        # 截断到 top_k
        results = results[:top_k]

        # 内容级去重（多知识库检索时可能有重复内容）
        results = self._deduplicate_results(results)

        # 标注优先匹配：将匹配到的标注结果插入到最前面
        annotation_results = await self._match_annotations(
            query, knowledge_base_ids, embedding_model_id,
            score_threshold=score_threshold,
            dimensions=first_kb.embedding_dimensions,
        )
        if annotation_results:
            for r in annotation_results:
                r.match_source = 'annotation'
            annotation_results = filter_retrieval_results(
                annotation_results,
                exclude_segment_ids=exclude_segment_ids,
                exclude_paragraph_ids=exclude_paragraph_ids,
            )
            # 标注结果置顶，去重后合并
            existing_ids = {r.segment_id for r in annotation_results}
            results = annotation_results + [r for r in results if r.segment_id not in existing_ids]
            results = results[:top_k]

        # 填充知识库名称和文档名称
        await self._fill_names(results, kb_map)

        # 兼容旧数据 parent_segment_id 回填（Paragraph 已在 Rerank 前填充）
        await self._fill_parent_content(results)

        # 更新命中次数
        segment_ids = [r.segment_id for r in results]
        if segment_ids:
            await self._update_hit_counts(segment_ids)

        elapsed = int((time.time() - start_time) * 1000)
        rerank_info = ', rerank=ON' if rerank_enabled else ''
        logger.info(f'检索完成: {len(results)} 条结果, 耗时 {elapsed}ms, 模式={retrieval_mode}{rerank_info}')

        return results

    @staticmethod
    def get_context_content(result: RetrievalResult) -> str:
        """获取用于 LLM 的上下文内容：优先逻辑段完整内容"""
        parent_content = getattr(result, 'parent_content', None)
        if parent_content and str(parent_content).strip():
            return str(parent_content)
        return result.content or ''

    @staticmethod
    def _format_paragraph_display_content(title: Optional[str], content: str) -> str:
        """组装逻辑段展示内容，避免 Markdown 标题重复拼接"""
        content = (content or '').strip()
        title = (title or '').strip()
        if not title:
            return content
        if content.startswith(title):
            return content
        first_line = content.split('\n', 1)[0].strip()
        if first_line == title:
            return content
        normalized_title = title.lstrip('#').strip()
        if first_line.lstrip('#').strip() == normalized_title:
            return content
        return f'{title}\n{content}' if content else title

    async def _rerank_results(
        self,
        query: str,
        results: List[RetrievalResult],
        rerank_model_id: str,
        top_n: int,
    ) -> List[RetrievalResult]:
        """使用 Rerank 模型对检索结果重排序"""
        from ai_platform.knowledge.services.rerank_service import RerankService

        try:
            rerank_service = RerankService(self._db)
            documents = [self.get_context_content(r) for r in results]

            rerank_results = await rerank_service.rerank(
                model_id=rerank_model_id,
                query=query,
                documents=documents,
                top_n=top_n,
            )

            # 按 rerank 分数重新排列结果
            reranked = []
            for rr in rerank_results:
                if 0 <= rr.index < len(results):
                    result = results[rr.index]
                    result.score = round(rr.relevance_score, 4)
                    reranked.append(result)

            logger.info(f'Rerank 完成: {len(results)} -> {len(reranked)} 条结果')
            return reranked

        except Exception as e:
            logger.warning(f'Rerank 失败，使用原始排序: {e}')
            return results

    async def _vector_search(
        self,
        query: str,
        knowledge_base_ids: List[str],
        embedding_model_id: str,
        top_k: int = 10,
        score_threshold: float = 0.0,
        dimensions: Optional[int] = None,
        metadata_filter: Optional[Dict[str, Any]] = None,
        exclude_segment_ids: Optional[List[str]] = None,
        exclude_paragraph_ids: Optional[List[str]] = None,
    ) -> List[RetrievalResult]:
        """向量检索（通过 Qdrant 余弦相似度）"""
        if not embedding_model_id:
            logger.warning('未配置 Embedding 模型，跳过向量检索')
            return []

        try:
            query_embedding = await self._embedding_service.embed_text(
                model_id=embedding_model_id,
                text=query,
                dimensions=dimensions,
            )
        except Exception as e:
            logger.error(f'查询向量化失败: {e}')
            return []

        # 对每个知识库分别搜索（每个知识库对应一个 Qdrant collection）
        all_hits = []
        for kb_id in knowledge_base_ids:
            hits = await self._vector_store.search(
                knowledge_base_id=kb_id,
                query_vector=query_embedding,
                top_k=top_k,
                score_threshold=score_threshold,
                exclude_segment_ids=exclude_segment_ids,
                exclude_paragraph_ids=exclude_paragraph_ids,
            )
            all_hits.extend(hits)

        if not all_hits:
            return []

        # 按分数排序
        all_hits.sort(key=lambda h: h.score, reverse=True)
        all_hits = all_hits[:top_k]

        # 从业务数据库获取分段详情
        segment_ids = [h.id for h in all_hits]
        score_map = {h.id: h.score for h in all_hits}

        seg_result = await self._db.execute(
            select(KnowledgeSegment).where(
                KnowledgeSegment.id.in_(segment_ids),
                KnowledgeSegment.is_deleted == False,
                KnowledgeSegment.enabled == True,
            )
        )
        segments = {str(s.id): s for s in seg_result.scalars().all()}

        results = []
        for hit in all_hits:
            seg = segments.get(hit.id)
            if not seg:
                continue
            # Q&A 模式：question 用于匹配，返回 answer 作为 content
            content = seg.answer if seg.answer else seg.content
            meta = dict(seg.extra_metadata) if seg.extra_metadata else {}
            if seg.answer:
                meta['question'] = seg.content
                meta['chunk_mode'] = 'qa'
            results.append(RetrievalResult(
                segment_id=str(seg.id),
                document_id=str(seg.document_id),
                knowledge_base_id=str(seg.knowledge_base_id),
                paragraph_id=str(seg.paragraph_id) if seg.paragraph_id else None,
                content=content,
                score=round(score_map.get(hit.id, 0.0), 4),
                token_count=seg.token_count or 0,
                page_number=seg.page_number,
                metadata=meta,
                keywords=seg.keywords,
            ))

        return results

    async def _fulltext_search(
        self,
        query: str,
        knowledge_base_ids: List[str],
        top_k: int = 10,
        metadata_filter: Optional[Dict[str, Any]] = None,
        exclude_segment_ids: Optional[List[str]] = None,
        exclude_paragraph_ids: Optional[List[str]] = None,
    ) -> List[RetrievalResult]:
        """全文检索（通过 Elasticsearch）"""
        from ai_platform.knowledge.fulltext_store import get_fulltext_store
        from ai_platform.knowledge.services.rechat_service import filter_retrieval_results
        from ai_platform.knowledge.services.term_service import TermService
        from ai_platform.knowledge.services.term_tokenizer import prepare_fulltext_query

        try:
            term_service = TermService(self._db)
            terms = await term_service.get_term_contents_for_kbs(knowledge_base_ids)
            search_query, term_keywords = prepare_fulltext_query(query, terms)

            fulltext_store = get_fulltext_store()
            hits = await fulltext_store.search_segments(
                query=search_query,
                knowledge_base_ids=knowledge_base_ids,
                top_k=top_k,
                metadata_filter=metadata_filter,
                enabled=True,
                term_keywords=term_keywords or None,
                exclude_segment_ids=exclude_segment_ids or None,
            )
        except Exception as e:
            logger.error(f'Elasticsearch 全文检索失败: {e}')
            message = str(e) if str(e) else '全文检索服务不可用，请检查 Elasticsearch 配置'
            raise RuntimeError(message) from e

        if not hits:
            return []

        segment_ids = [hit.id for hit in hits]
        score_map = {hit.id: hit.score for hit in hits}

        seg_result = await self._db.execute(
            select(KnowledgeSegment).where(
                KnowledgeSegment.id.in_(segment_ids),
                KnowledgeSegment.is_deleted == False,
                KnowledgeSegment.enabled == True,
            )
        )
        segments = {str(s.id): s for s in seg_result.scalars().all()}

        results = []
        for hit in hits:
            seg = segments.get(hit.id)
            if not seg:
                continue
            content = seg.answer if seg.answer else seg.content
            meta = dict(seg.extra_metadata) if seg.extra_metadata else {}
            if seg.answer:
                meta['question'] = seg.content
                meta['chunk_mode'] = 'qa'
            results.append(RetrievalResult(
                segment_id=str(seg.id),
                document_id=str(seg.document_id),
                knowledge_base_id=str(seg.knowledge_base_id),
                paragraph_id=str(seg.paragraph_id) if seg.paragraph_id else None,
                content=content,
                score=round(score_map.get(hit.id, 0.0), 4),
                token_count=seg.token_count or 0,
                page_number=seg.page_number,
                metadata=meta,
                keywords=seg.keywords,
            ))

        return filter_retrieval_results(
            results,
            exclude_segment_ids=exclude_segment_ids,
            exclude_paragraph_ids=exclude_paragraph_ids,
        )

    def _rrf_merge(
        self,
        vector_results: List[RetrievalResult],
        fulltext_results: List[RetrievalResult],
    ) -> List[RetrievalResult]:
        """
        RRF (Reciprocal Rank Fusion) 融合排序
        
        RRF_score = sum(1 / (k + rank_i)) for each result list
        """
        scores = {}  # segment_id -> (rrf_score, result)

        # 向量检索结果排名
        for rank, result in enumerate(vector_results):
            rrf_score = 1.0 / (RRF_K + rank + 1)
            if result.segment_id in scores:
                old_score, old_result = scores[result.segment_id]
                scores[result.segment_id] = (old_score + rrf_score, old_result)
            else:
                scores[result.segment_id] = (rrf_score, result)

        # 全文检索结果排名
        for rank, result in enumerate(fulltext_results):
            rrf_score = 1.0 / (RRF_K + rank + 1)
            if result.segment_id in scores:
                old_score, old_result = scores[result.segment_id]
                scores[result.segment_id] = (old_score + rrf_score, old_result)
            else:
                scores[result.segment_id] = (rrf_score, result)

        # 按 RRF 分数排序
        sorted_items = sorted(scores.values(), key=lambda x: x[0], reverse=True)

        if not sorted_items:
            return []

        # 归一化分数到 0-1
        # RRF 单条结果的理论最大分数为 2/(k+1)（同时出现在两个列表的第一名）
        # 使用理论最大值归一化，避免单条结果被归一化为 100%
        theoretical_max = 2.0 / (RRF_K + 1)

        results = []
        for rrf_score, result in sorted_items:
            normalized_score = min(rrf_score / theoretical_max, 1.0)
            result.score = round(normalized_score, 4)
            results.append(result)

        return results

    @staticmethod
    def _deduplicate_results(results: List[RetrievalResult], similarity_threshold: float = 0.95) -> List[RetrievalResult]:
        """
        内容级去重（多知识库检索时可能有重复内容）

        使用内容前 200 字符的相似度判断是否重复，保留分数最高的。
        """
        if len(results) <= 1:
            return results

        deduplicated = []
        seen_contents = []

        for r in results:
            content_key = r.content[:200].strip().lower()
            is_dup = False
            for seen in seen_contents:
                # 简单的字符重叠率判断
                if content_key == seen:
                    is_dup = True
                    break
                # 如果前 200 字符有 95% 以上重叠，视为重复
                shorter = min(len(content_key), len(seen))
                if shorter > 0:
                    common = sum(1 for a, b in zip(content_key, seen) if a == b)
                    if common / shorter >= similarity_threshold:
                        is_dup = True
                        break
            if not is_dup:
                deduplicated.append(r)
                seen_contents.append(content_key)

        return deduplicated

    @staticmethod
    def _deduplicate_by_paragraph(results: List[RetrievalResult]) -> List[RetrievalResult]:
        """同一逻辑段只保留分数最高的检索块"""
        if len(results) <= 1:
            return results

        best_by_paragraph: Dict[str, RetrievalResult] = {}
        no_paragraph: List[RetrievalResult] = []

        for result in results:
            paragraph_id = getattr(result, 'paragraph_id', None)
            if not paragraph_id:
                no_paragraph.append(result)
                continue
            existing = best_by_paragraph.get(paragraph_id)
            if not existing or result.score > existing.score:
                best_by_paragraph[paragraph_id] = result

        deduplicated = list(best_by_paragraph.values()) + no_paragraph
        deduplicated.sort(key=lambda item: item.score, reverse=True)
        return deduplicated

    async def _fill_parent_content(self, results: List[RetrievalResult]):
        """填充逻辑段完整内容（Paragraph 层上下文）"""
        if not results:
            return

        segment_ids = [r.segment_id for r in results if r.segment_id]
        if not segment_ids:
            return

        seg_result = await self._db.execute(
            select(
                KnowledgeSegment.id,
                KnowledgeSegment.paragraph_id,
                KnowledgeSegment.parent_segment_id,
            ).where(
                KnowledgeSegment.id.in_(segment_ids),
                KnowledgeSegment.is_deleted == False,
            )
        )

        paragraph_map: Dict[str, str] = {}
        parent_map: Dict[str, str] = {}
        for row in seg_result:
            seg_id = str(row.id)
            if row.paragraph_id:
                paragraph_map[seg_id] = str(row.paragraph_id)
            elif row.parent_segment_id:
                parent_map[seg_id] = str(row.parent_segment_id)

        if paragraph_map:
            paragraph_ids = list(set(paragraph_map.values()))
            paragraph_result = await self._db.execute(
                select(
                    KnowledgeParagraph.id,
                    KnowledgeParagraph.title,
                    KnowledgeParagraph.content,
                ).where(
                    KnowledgeParagraph.id.in_(paragraph_ids),
                    KnowledgeParagraph.is_deleted == False,
                    KnowledgeParagraph.enabled == True,
                )
            )
            paragraph_content_map = {}
            for row in paragraph_result:
                paragraph_content_map[str(row.id)] = self._format_paragraph_display_content(
                    row.title, row.content or ''
                )

            for result in results:
                paragraph_id = paragraph_map.get(result.segment_id)
                if paragraph_id:
                    result.parent_content = paragraph_content_map.get(paragraph_id)

        if not parent_map:
            return

        parent_ids = list(set(parent_map.values()))
        parent_result = await self._db.execute(
            select(KnowledgeSegment.id, KnowledgeSegment.content).where(
                KnowledgeSegment.id.in_(parent_ids),
                KnowledgeSegment.is_deleted == False,
            )
        )
        parent_content_map = {str(row.id): row.content for row in parent_result}

        for result in results:
            if result.parent_content:
                continue
            parent_id = parent_map.get(result.segment_id)
            if parent_id:
                result.parent_content = parent_content_map.get(parent_id)

    async def _get_knowledge_bases(self, kb_ids: List[str]) -> Dict[str, KnowledgeBase]:
        """批量获取知识库"""
        result = await self._db.execute(
            select(KnowledgeBase).where(
                KnowledgeBase.id.in_(kb_ids),
                KnowledgeBase.is_deleted == False,
            )
        )
        kbs = result.scalars().all()
        return {str(kb.id): kb for kb in kbs}

    async def _fill_names(self, results: List[RetrievalResult], kb_map: Dict[str, KnowledgeBase]):
        """填充知识库名称和文档名称"""
        if not results:
            return

        # 获取文档名称
        doc_ids = list({r.document_id for r in results})
        doc_result = await self._db.execute(
            select(
                KnowledgeDocument.id,
                KnowledgeDocument.name,
                KnowledgeDocument.file_id,
                KnowledgeDocument.file_type,
            ).where(
                KnowledgeDocument.id.in_(doc_ids)
            )
        )
        doc_map = {
            row.id: {
                'name': row.name,
                'file_id': row.file_id,
                'file_type': row.file_type,
            }
            for row in doc_result
        }

        for result in results:
            doc_info = doc_map.get(result.document_id, {})
            result.document_name = doc_info.get('name', '')
            result.file_id = doc_info.get('file_id')
            result.file_type = doc_info.get('file_type')
            kb = kb_map.get(result.knowledge_base_id)
            result.knowledge_base_name = kb.name if kb else ''

    async def _update_hit_counts(self, segment_ids: List[str]):
        """更新分段命中次数（兼容所有数据库）"""
        if not segment_ids:
            return
        try:
            from sqlalchemy import update
            await self._db.execute(
                update(KnowledgeSegment)
                .where(KnowledgeSegment.id.in_(segment_ids))
                .values(hit_count=func.coalesce(KnowledgeSegment.hit_count, 0) + 1)
            )
            await self._db.commit()
        except Exception as e:
            logger.warning(f'更新命中次数失败: {e}')
            try:
                await self._db.rollback()
            except Exception:
                pass

    async def _match_annotations(
        self,
        query: str,
        knowledge_base_ids: List[str],
        embedding_model_id: Optional[str],
        score_threshold: float = 0.5,
        dimensions: Optional[int] = None,
        max_results: int = 3,
    ) -> List[RetrievalResult]:
        """
        匹配标注（Q&A 对）

        通过向量相似度匹配标注的 question，返回对应的 answer。
        标注结果优先级高于普通分段。
        """
        from ai_platform.knowledge.models import KnowledgeAnnotation

        if not embedding_model_id:
            return []

        try:
            # 向量化查询
            query_embedding = await self._embedding_service.embed_text(
                model_id=embedding_model_id,
                text=query,
                dimensions=dimensions if dimensions else None,
            )

            # 在 Qdrant 中搜索标注向量（payload.type == 'annotation'）
            all_hits = []
            for kb_id in knowledge_base_ids:
                try:
                    hits = await self._vector_store.search(
                        knowledge_base_id=kb_id,
                        query_vector=query_embedding,
                        top_k=max_results,
                        score_threshold=score_threshold,
                        filter_conditions={'type': 'annotation'},
                    )
                    all_hits.extend(hits)
                except Exception as e:
                    logger.warning(f'标注向量搜索失败 (kb={kb_id}): {e}')
                    continue

            if not all_hits:
                return []

            # 按分数排序取 top
            all_hits.sort(key=lambda h: h.score, reverse=True)
            all_hits = all_hits[:max_results]

            # 从数据库获取标注详情
            annotation_ids = [h.id for h in all_hits]
            score_map = {h.id: h.score for h in all_hits}

            ann_result = await self._db.execute(
                select(KnowledgeAnnotation).where(
                    KnowledgeAnnotation.id.in_(annotation_ids),
                    KnowledgeAnnotation.is_deleted == False,
                    KnowledgeAnnotation.enabled == True,
                )
            )
            annotations = {str(a.id): a for a in ann_result.scalars().all()}

            results = []
            for hit in all_hits:
                ann = annotations.get(hit.id)
                if not ann:
                    continue
                # 标注结果：content 返回 answer，segment_id 用 annotation id
                results.append(RetrievalResult(
                    segment_id=str(ann.id),
                    document_id='',
                    document_name='[Q&A]',
                    knowledge_base_id=str(ann.knowledge_base_id),
                    content=ann.answer,
                    score=round(score_map.get(hit.id, 0.0), 4),
                    token_count=0,
                    metadata={'type': 'annotation', 'question': ann.question},
                ))

            # 更新标注命中次数
            if annotation_ids:
                try:
                    from sqlalchemy import update
                    await self._db.execute(
                        update(KnowledgeAnnotation)
                        .where(KnowledgeAnnotation.id.in_(annotation_ids))
                        .values(hit_count=func.coalesce(KnowledgeAnnotation.hit_count, 0) + 1)
                    )
                    await self._db.commit()
                except Exception:
                    pass

            return results

        except Exception as e:
            logger.warning(f'标注匹配失败: {e}')
            return []
