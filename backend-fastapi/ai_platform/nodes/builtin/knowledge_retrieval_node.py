"""
知识库检索节点

在 AI 工作流中检索知识库，返回与查询最相关的文档分段
支持向量检索、全文检索和混合检索
"""
import logging
import time
from typing import Any, Dict, List

from ..base import BaseNode, NodeContext, NodeResult
from ..registry import NodeRegistry

logger = logging.getLogger(__name__)


@NodeRegistry.register
class KnowledgeRetrievalNode(BaseNode):
    """
    知识库检索节点

    从指定知识库中检索与查询文本最相关的文档分段，
    输出可直接作为 LLM 节点的上下文使用
    """

    node_type = 'knowledge_retrieval'
    node_name = '知识库检索'
    node_category = 'knowledge'
    node_icon = 'BookOpen'
    node_description = '从知识库中检索相关文档，为 LLM 提供上下文'

    inputs = [
        {
            'name': 'query',
            'type': 'string',
            'description': '检索查询文本',
        },
    ]

    outputs = [
        {
            'name': 'results',
            'type': 'array',
            'description': '检索结果列表',
        },
        {
            'name': 'context',
            'type': 'string',
            'description': '拼接后的上下文文本',
        },
    ]

    def execute(self, context: NodeContext) -> NodeResult:
        """同步执行（不支持，需要异步）"""
        return NodeResult(
            success=False,
            error='知识库检索节点必须异步执行',
        )

    async def execute_async(self, context: NodeContext) -> NodeResult:
        """异步执行知识库检索"""
        start_time = time.time()

        try:
            # 读取配置
            knowledge_base_ids = self.config.get('knowledge_base_ids', [])
            query_template = self.config.get('query', '')
            top_k = self.config.get('top_k', 5)
            score_threshold = self.config.get('score_threshold', 0.5)
            retrieval_mode = self.config.get('retrieval_mode', None)
            rerank_enabled = self.config.get('rerank_enabled', None)
            rerank_model_id = self.config.get('rerank_model_id', None)
            re_chat = bool(self.config.get('re_chat') or context.get_variable('re_chat', False))
            exclude_segment_ids = list(self.config.get('exclude_segment_ids') or [])
            exclude_paragraph_ids = list(self.config.get('exclude_paragraph_ids') or [])
            output_variable = (self.config.get('output_variable') or '').strip() or 'knowledge_results'
            context_variable = (self.config.get('context_variable') or '').strip() or 'knowledge_context'
            context_template = self.config.get('context_template', '')

            if not knowledge_base_ids:
                return NodeResult(
                    success=False,
                    error='未配置知识库',
                    elapsed_time=int((time.time() - start_time) * 1000),
                )

            # 解析查询模板中的变量
            query = context.resolve_template(query_template) if query_template else context.user_input
            if not query or not query.strip():
                return NodeResult(
                    success=False,
                    error='检索查询文本为空',
                    elapsed_time=int((time.time() - start_time) * 1000),
                )

            db = context.db_session
            if not db:
                return NodeResult(
                    success=False,
                    error='数据库会话不可用',
                    elapsed_time=int((time.time() - start_time) * 1000),
                )

            conversation_id = context.metadata.get('conversation_id')
            if re_chat and conversation_id:
                from ai_platform.knowledge.services.rechat_service import collect_exclude_ids_from_conversation
                history_segment_ids, history_paragraph_ids = await collect_exclude_ids_from_conversation(
                    db,
                    str(conversation_id),
                    query,
                )
                exclude_segment_ids = list({*exclude_segment_ids, *history_segment_ids})
                exclude_paragraph_ids = list({*exclude_paragraph_ids, *history_paragraph_ids})

            from ai_platform.knowledge.services.rag_context_service import (
                build_knowledge_retrieval_output,
                log_retrieval,
            )
            from ai_platform.knowledge.services.retrieval_service import RetrievalService

            service = RetrievalService(db)
            results = await service.retrieve(
                query=query,
                knowledge_base_ids=knowledge_base_ids,
                top_k=top_k,
                score_threshold=score_threshold,
                retrieval_mode=retrieval_mode,
                rerank_enabled=rerank_enabled,
                rerank_model_id=rerank_model_id,
                exclude_segment_ids=exclude_segment_ids or None,
                exclude_paragraph_ids=exclude_paragraph_ids or None,
            )

            elapsed_ms = int((time.time() - start_time) * 1000)
            try:
                await log_retrieval(
                    db,
                    query=query,
                    knowledge_base_ids=knowledge_base_ids,
                    results=results,
                    retrieval_mode=retrieval_mode,
                    top_k=top_k,
                    score_threshold=score_threshold,
                    rerank_enabled=rerank_enabled,
                    elapsed_time=elapsed_ms,
                    source='workflow',
                )
            except Exception as log_error:
                logger.warning('记录工作流检索日志失败: %s', log_error)

            if context_template:
                context_text = context.resolve_template(context_template)
                output_payload = build_knowledge_retrieval_output(
                    query,
                    results,
                    context_text=context_text,
                )
            else:
                output_payload = build_knowledge_retrieval_output(query, results)

            elapsed_time = elapsed_ms

            return NodeResult(
                success=True,
                output=output_payload,
                output_variables={
                    output_variable: output_payload['results'],
                    context_variable: output_payload['context'],
                    f'{output_variable}_total': output_payload['total'],
                },
                elapsed_time=elapsed_time,
                metadata={
                    'query': query,
                    'knowledge_base_ids': knowledge_base_ids,
                    'top_k': top_k,
                    'score_threshold': score_threshold,
                    'retrieval_mode': retrieval_mode,
                    'rerank_enabled': rerank_enabled,
                    'result_count': output_payload['total'],
                },
            )

        except Exception as e:
            logger.exception(f'知识库检索节点执行失败: {e}')
            elapsed_time = int((time.time() - start_time) * 1000)
            return NodeResult(
                success=False,
                error=f'检索失败: {str(e)}',
                elapsed_time=elapsed_time,
            )

    @classmethod
    def get_config_schema(cls) -> Dict[str, Any]:
        """获取配置 Schema"""
        return {
            'type': 'object',
            'properties': {
                'knowledge_base_ids': {
                    'type': 'array',
                    'title': '知识库',
                    'description': '选择要检索的知识库',
                    'items': {'type': 'string'},
                },
                'query': {
                    'type': 'string',
                    'title': '查询文本',
                    'description': '支持变量引用，如 {{user_input}}，留空则使用用户输入',
                },
                'top_k': {
                    'type': 'integer',
                    'title': '返回数量',
                    'default': 5,
                    'minimum': 1,
                    'maximum': 20,
                },
                'score_threshold': {
                    'type': 'number',
                    'title': '相似度阈值',
                    'default': 0.5,
                    'minimum': 0,
                    'maximum': 1,
                },
                'retrieval_mode': {
                    'type': 'string',
                    'title': '检索模式',
                    'description': '留空则使用知识库默认配置',
                    'enum': ['vector', 'fulltext', 'hybrid'],
                },
                'rerank_enabled': {
                    'type': 'boolean',
                    'title': '启用重排序',
                    'description': '不设置则使用知识库默认配置',
                    'default': None,
                },
                'rerank_model_id': {
                    'type': 'string',
                    'title': '重排序模型',
                    'description': '不设置则使用知识库默认配置',
                },
                'output_variable': {
                    'type': 'string',
                    'title': '结果变量名',
                    'default': 'knowledge_results',
                },
                'context_variable': {
                    'type': 'string',
                    'title': '上下文变量名',
                    'default': 'knowledge_context',
                },
            },
            'required': ['knowledge_base_ids'],
        }
