"""
Text-to-Schema 节点

将自然语言业务描述转换为 canonical 数据库表结构设计
"""
import json
import logging
import re
import time
from typing import Any, Dict, List, Optional, Tuple, AsyncGenerator

from core.database_manager.ddl_builder import (
    normalize_db_type,
    normalize_foreign_key_name,
    sanitize_field_comment,
)

from ..base import BaseNode, NodeContext, NodeResult
from ..registry import NodeRegistry

logger = logging.getLogger(__name__)

CANONICAL_TYPES = [
    'varchar', 'char', 'text', 'int', 'bigint', 'smallint',
    'decimal', 'numeric', 'float', 'double', 'datetime', 'date', 'time',
    'boolean', 'json',
]

TEXT_TO_SCHEMA_TOOL = {
    'name': 'generate_table_schema',
    'description': '根据用户的自然语言业务描述生成数据库表结构设计',
    'parameters': {
        'type': 'object',
        'properties': {
            'thought': {
                'type': 'string',
                'description': '分析思路，简要描述如何理解业务需求并设计表结构',
            },
            'main_table': {
                'type': 'object',
                'description': '主表设计',
                'properties': {
                    'table_name': {
                        'type': 'string',
                        'description': '主表名，snake_case 英文',
                    },
                    'alias': {
                        'type': 'string',
                        'description': '主表中文别名/业务名称',
                    },
                    'fields': {
                        'type': 'array',
                        'description': '业务字段列表（不含 id 和 sys_* 系统字段）',
                        'items': {'$ref': '#/$defs/field'},
                    },
                },
                'required': ['table_name', 'alias', 'fields'],
            },
            'sub_tables': {
                'type': 'array',
                'description': '从表列表（可选）',
                'items': {
                    'type': 'object',
                    'properties': {
                        'table_name': {
                            'type': 'string',
                            'description': '从表名，snake_case 英文',
                        },
                        'alias': {
                            'type': 'string',
                            'description': '从表中文别名',
                        },
                        'foreign_key': {
                            'type': 'string',
                            'description': '已废弃，平台固定使用 {主表名}_id，无需填写',
                        },
                        'relation_type': {
                            'type': 'string',
                            'enum': ['one-to-many', 'one-to-one'],
                            'description': '关联类型',
                        },
                        'fields': {
                            'type': 'array',
                            'items': {'$ref': '#/$defs/field'},
                        },
                    },
                    'required': ['table_name', 'alias', 'fields'],
                },
            },
        },
        'required': ['thought', 'main_table'],
        '$defs': {
            'field': {
                'type': 'object',
                'properties': {
                    'name': {
                        'type': 'string',
                        'description': '字段名，snake_case 英文',
                    },
                    'type': {
                        'type': 'string',
                        'enum': CANONICAL_TYPES,
                        'description': 'canonical 字段类型',
                    },
                    'comment': {
                        'type': 'string',
                        'description': '字段中文注释',
                    },
                    'nullable': {
                        'type': 'boolean',
                        'description': '是否可空',
                    },
                    'maxLength': {
                        'type': 'integer',
                        'description': 'varchar/char 最大长度，默认 255',
                    },
                    'precision': {
                        'type': 'integer',
                        'description': 'decimal/numeric 精度，默认 10',
                    },
                    'scale': {
                        'type': 'integer',
                        'description': 'decimal/numeric 小数位，默认 2',
                    },
                },
                'required': ['name', 'type', 'comment'],
            },
        },
    },
}

TEXT_TO_SCHEMA_SYSTEM_PROMPT_FC = """你是一个专业的数据库表结构设计助手，擅长将业务需求转换为规范的表结构。

## 数据库信息
数据库类型: {db_type}

## 设计规范
1. 表名和字段名使用 snake_case 英文，如 purchase_apply、applicant_name
2. 字段类型必须使用 canonical 类型，禁止输出方言类型（如 INTEGER、NVARCHAR）
3. 可用 canonical 类型: {canonical_types}
4. 不要生成 id、sys_*、is_deleted、sort 等系统字段，平台会自动补充 id 作为主键
5. 不要将业务字段设为主键；学号、编号等唯一标识用普通 varchar/int 字段即可
6. varchar 必须提供 maxLength（默认 255）；decimal/numeric 必须提供 precision 和 scale（默认 10/2）
7. 主表承载核心业务实体；明细、日志类数据放从表
8. 从表不要生成外键字段（平台固定自动添加 {{主表名}}_id），fields 中只放业务字段
9. 字段 comment 只写业务含义（如「学号」「商品编码」），禁止出现「主键」「外键」等数据库术语
10. 合理推断字段是否 nullable：业务必填字段设为 false
11. 用户可能附带图片或文件（如 Excel、截图），请结合附件内容理解业务需求并设计表结构

## 注意事项
- 表名不能与 SQL 保留字冲突
- 金额类字段用 decimal；状态类用 varchar 或 int；日期时间用 datetime

请使用 generate_table_schema 函数返回结果。
"""

TEXT_TO_SCHEMA_REVISION_CONTEXT = """

## 当前表结构
用户可能基于已有设计继续修改。请在理解历史对话后，输出**完整**的新表结构（不要只输出 diff）：
```json
{current_schema}
```
"""

TEXT_TO_SCHEMA_SYSTEM_PROMPT = """你是一个专业的数据库表结构设计助手。

## 数据库信息
数据库类型: {db_type}

## 设计规范
1. 表名和字段名使用 snake_case 英文
2. 字段类型使用 canonical 类型: {canonical_types}
3. 不要生成系统字段（id、sys_*、is_deleted、sort），平台会自动添加 id 主键
4. 业务字段不要设为主键；唯一标识用普通字段
5. 从表不要生成 {{主表名}}_id 外键字段；comment 禁止写「主键」「外键」
6. varchar 提供 maxLength；decimal 提供 precision/scale

## 输出格式
严格输出 JSON，不要其他内容：
{{
  "thought": "分析思路",
  "main_table": {{
    "table_name": "table_name",
    "alias": "中文名",
    "fields": [
      {{ "name": "field_name", "type": "varchar", "maxLength": 100, "comment": "字段说明", "nullable": false }}
    ]
  }},
  "sub_tables": []
}}
"""


SCHEMA_JSON_REPAIR_PROMPT = (
    '上一次回复不是合法 JSON。请根据当前对话与已有表结构，'
    '严格只输出 JSON 对象（含 thought、main_table、sub_tables），'
    '不要输出任何额外说明。'
)


@NodeRegistry.register
class TextToSchemaNode(BaseNode):
    """将自然语言转换为 canonical 表结构设计"""

    node_type = 'text_to_schema'
    node_name = 'Text-to-Schema'
    node_category = 'form'
    node_icon = 'database'
    node_description = '将自然语言业务描述转换为数据库表结构设计'

    inputs = [
        {
            'name': 'user_description',
            'type': 'string',
            'description': '用户的自然语言业务描述',
        },
    ]

    outputs = [
        {
            'name': 'schema_result',
            'type': 'object',
            'description': '表结构设计结果',
        },
    ]

    def execute(self, context: NodeContext) -> NodeResult:
        import asyncio

        loop = asyncio.get_event_loop()
        if loop.is_running():
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor() as executor:
                future = executor.submit(asyncio.run, self.execute_async(context))
                return future.result()
        return loop.run_until_complete(self.execute_async(context))

    async def execute_async(self, context: NodeContext) -> NodeResult:
        start_time = time.time()
        try:
            user_description = self.config.get('user_description', '')
            model_id = self.config.get('model_id', '')
            db_type = normalize_db_type(self.config.get('db_type', 'postgresql'))
            conversation_history = self.config.get('conversation_history') or []
            current_schema = self.config.get('current_schema')
            attachments_input = self.config.get('attachments') or []

            if user_description:
                user_description = context.resolve_template(user_description)

            user_description = str(user_description or '').strip()

            if isinstance(attachments_input, str):
                try:
                    attachments_input = json.loads(attachments_input)
                except json.JSONDecodeError:
                    attachments_input = []

            from ai_platform.utils.llm_attachment_utils import (
                resolve_llm_attachments,
                resolve_model_capabilities,
                validate_image_attachments_readable,
            )

            resolved_attachments = await resolve_llm_attachments(
                context.db_session,
                attachments_input,
                model_id=model_id,
            )

            if not user_description and not resolved_attachments:
                return NodeResult(success=False, error='请输入业务需求描述或上传图片/文件')

            if not model_id:
                return NodeResult(success=False, error='请选择 LLM 模型')

            image_error = validate_image_attachments_readable(resolved_attachments)
            if image_error:
                return NodeResult(success=False, error=image_error)

            if isinstance(conversation_history, str):
                try:
                    conversation_history = json.loads(conversation_history)
                except json.JSONDecodeError:
                    conversation_history = []

            if isinstance(current_schema, str) and current_schema.strip():
                try:
                    current_schema = json.loads(current_schema)
                except json.JSONDecodeError:
                    current_schema = None

            from ai_platform.services.llm_service import LLMService

            llm_service = LLMService(context.db_session)
            llm_result = None
            use_function_calling = bool(self.config.get('use_function_calling', True))
            model_caps = await resolve_model_capabilities(context.db_session, model_id)
            model_name_lower = model_caps['model_name'].lower()

            if not model_caps['supports_function_call']:
                use_function_calling = False
            if 'reasoner' in model_name_lower or 'thinking' in model_name_lower:
                use_function_calling = False
            if resolved_attachments:
                use_function_calling = False

            canonical_types_str = ', '.join(CANONICAL_TYPES)

            if use_function_calling:
                try:
                    messages = self._build_chat_messages(
                        db_type=db_type,
                        canonical_types_str=canonical_types_str,
                        user_description=user_description,
                        conversation_history=conversation_history,
                        current_schema=current_schema,
                        use_function_calling=True,
                        attachments=resolved_attachments,
                    )
                    response = await llm_service.chat_async(
                        model_id=model_id,
                        messages=messages,
                        temperature=0.1,
                        max_tokens=4096,
                        tools=[TEXT_TO_SCHEMA_TOOL],
                        tool_choice='required',
                    )
                    if response.tool_calls:
                        tool_call = response.tool_calls[0]
                        if tool_call.name == 'generate_table_schema':
                            arguments = tool_call.arguments
                            if isinstance(arguments, str):
                                llm_result = json.loads(arguments)
                            else:
                                llm_result = arguments
                            logger.info('TextToSchemaNode - Function Calling 成功')
                except Exception as fc_error:
                    logger.warning('TextToSchemaNode - Function Calling 失败: %s', fc_error)
                    llm_result = None

            if not llm_result:
                messages = self._build_chat_messages(
                    db_type=db_type,
                    canonical_types_str=canonical_types_str,
                    user_description=user_description,
                    conversation_history=conversation_history,
                    current_schema=current_schema,
                    use_function_calling=False,
                    attachments=resolved_attachments,
                )
                response = await llm_service.chat_async(
                    model_id=model_id,
                    messages=messages,
                    temperature=0.1,
                    max_tokens=4096,
                )
                llm_result = self._parse_llm_response(response.content)
                if not llm_result:
                    return NodeResult(
                        success=False,
                        error='LLM 响应解析失败，请重试',
                        metadata={'raw_response': response.content},
                    )

            normalized = self._normalize_result(llm_result)
            if not normalized.get('success'):
                return NodeResult(success=False, error=normalized.get('error', '结构校验失败'))

            elapsed_time = int((time.time() - start_time) * 1000)
            result_data = normalized['data']

            return NodeResult(
                success=True,
                output=result_data,
                output_variables={
                    'schema_result': result_data,
                    'thought': result_data.get('thought', ''),
                },
                metadata={'elapsed_ms': elapsed_time},
            )
        except Exception as exc:
            logger.exception('TextToSchemaNode 执行失败: %s', exc)
            return NodeResult(success=False, error=f'节点执行失败: {str(exc)}')

    async def stream_events_async(
        self,
        context: NodeContext,
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """流式执行，产出 thought / complete / error 事件。"""
        try:
            prepared = await self._prepare_stream_context(context)
            if prepared.get('error'):
                yield {'type': 'error', 'message': prepared['error']}
                return

            from ai_platform.services.llm_service import LLMService
            from ai_platform.utils.llm_attachment_utils import (
                build_thinking_request_kwargs,
            )

            llm_service = LLMService(context.db_session)
            enable_thinking = bool(prepared.get('enable_thinking', True))
            user_description = prepared['user_description']
            has_attachments = bool(prepared.get('resolved_attachments'))
            has_current_design = bool(prepared.get('current_schema'))

            from ai_platform.utils.form_ai_intent_utils import (
                INTENT_CHAT,
                SCENARIO_SCHEMA,
                classify_form_ai_intent,
                stream_form_ai_chat_reply,
            )

            intent = await classify_form_ai_intent(
                llm_service=llm_service,
                model_id=prepared['model_id'],
                user_message=user_description,
                scenario=SCENARIO_SCHEMA,
                conversation_history=prepared['conversation_history'],
                has_attachments=has_attachments,
                has_current_design=has_current_design,
                provider_type=prepared.get('provider_type', ''),
                enable_thinking=False,
            )
            if intent == INTENT_CHAT:
                async for event in stream_form_ai_chat_reply(
                    llm_service=llm_service,
                    model_id=prepared['model_id'],
                    user_message=user_description,
                    scenario=SCENARIO_SCHEMA,
                    conversation_history=prepared['conversation_history'],
                    provider_type=prepared.get('provider_type', ''),
                    enable_thinking=enable_thinking,
                ):
                    yield event
                return

            canonical_types_str = ', '.join(CANONICAL_TYPES)
            messages = self._build_chat_messages(
                db_type=prepared['db_type'],
                canonical_types_str=canonical_types_str,
                user_description=prepared['user_description'],
                conversation_history=prepared['conversation_history'],
                current_schema=prepared['current_schema'],
                use_function_calling=False,
                attachments=prepared['resolved_attachments'],
            )

            reasoning_content = ''
            content_buffer = ''
            thinking_kwargs = build_thinking_request_kwargs(
                prepared.get('provider_type', ''),
                enable_thinking=enable_thinking,
            )
            async for chunk in llm_service.chat_stream(
                model_id=prepared['model_id'],
                messages=messages,
                temperature=0.1,
                max_tokens=4096,
                **thinking_kwargs,
            ):
                if enable_thinking and chunk.reasoning_content:
                    reasoning_content += chunk.reasoning_content
                    yield {'type': 'thought', 'content': reasoning_content}
                if chunk.content:
                    content_buffer += chunk.content

            raw_response = content_buffer
            llm_result = self._parse_llm_response(content_buffer)
            if not llm_result:
                llm_result, raw_response, repair_reasoning = await self._chat_for_json_result(
                    llm_service=llm_service,
                    model_id=prepared['model_id'],
                    messages=messages,
                    thinking_kwargs=thinking_kwargs,
                )
                if enable_thinking and not reasoning_content and repair_reasoning:
                    reasoning_content = repair_reasoning
                    yield {'type': 'thought', 'content': reasoning_content}

            if not llm_result:
                yield {
                    'type': 'error',
                    'message': 'LLM 响应解析失败，请重试',
                    'raw_response': raw_response,
                }
                return

            normalized = self._normalize_result(llm_result)
            if not normalized.get('success'):
                yield {
                    'type': 'error',
                    'message': normalized.get('error', '结构校验失败'),
                }
                return

            result_data = normalized['data']
            summary_thought = str(result_data.get('thought', '') or '').strip()
            if reasoning_content and not summary_thought:
                result_data['thought'] = reasoning_content

            yield {
                'type': 'complete',
                'intent': 'design',
                'data': result_data,
                'reasoning': reasoning_content,
            }
        except Exception as exc:
            logger.exception('TextToSchemaNode 流式执行失败: %s', exc)
            yield {'type': 'error', 'message': f'节点执行失败: {str(exc)}'}

    async def _prepare_stream_context(
        self,
        context: NodeContext,
    ) -> Dict[str, Any]:
        user_description = str(self.config.get('user_description', '') or '').strip()
        model_id = self.config.get('model_id', '')
        db_type = normalize_db_type(self.config.get('db_type', 'postgresql'))
        conversation_history = self.config.get('conversation_history') or []
        current_schema = self.config.get('current_schema')
        attachments_input = self.config.get('attachments') or []

        if isinstance(conversation_history, str):
            try:
                conversation_history = json.loads(conversation_history)
            except json.JSONDecodeError:
                conversation_history = []

        if isinstance(current_schema, str) and current_schema.strip():
            try:
                current_schema = json.loads(current_schema)
            except json.JSONDecodeError:
                current_schema = None

        if isinstance(attachments_input, str):
            try:
                attachments_input = json.loads(attachments_input)
            except json.JSONDecodeError:
                attachments_input = []

        from ai_platform.utils.llm_attachment_utils import (
            build_thinking_request_kwargs,
            resolve_llm_attachments,
            resolve_model_capabilities,
            validate_image_attachments_readable,
        )

        resolved_attachments = await resolve_llm_attachments(
            context.db_session,
            attachments_input,
            model_id=model_id,
        )

        if not user_description and not resolved_attachments:
            return {'error': '请输入业务需求描述或上传图片/文件'}
        if not model_id:
            return {'error': '请选择 LLM 模型'}

        model_caps = await resolve_model_capabilities(context.db_session, model_id)

        image_error = validate_image_attachments_readable(resolved_attachments)
        if image_error:
            return {'error': image_error}

        return {
            'user_description': user_description,
            'model_id': model_id,
            'db_type': db_type,
            'conversation_history': conversation_history,
            'current_schema': current_schema,
            'resolved_attachments': resolved_attachments,
            'provider_type': model_caps.get('provider_type', ''),
            'enable_thinking': bool(self.config.get('enable_thinking', True)),
        }

    async def _chat_for_json_result(
        self,
        *,
        llm_service: Any,
        model_id: str,
        messages: List[Dict[str, Any]],
        thinking_kwargs: Optional[Dict[str, Any]] = None,
    ) -> Tuple[Optional[Dict[str, Any]], str, str]:
        request_kwargs = thinking_kwargs or {}
        response = await llm_service.chat_async(
            model_id=model_id,
            messages=messages,
            temperature=0.1,
            max_tokens=4096,
            **request_kwargs,
        )
        raw_content = str(response.content or '')
        reasoning_content = str(getattr(response, 'reasoning_content', '') or '')
        parsed = self._parse_llm_response(raw_content)
        if parsed:
            return parsed, raw_content, reasoning_content

        repair_messages = [
            *messages,
            {'role': 'assistant', 'content': raw_content},
            {'role': 'user', 'content': SCHEMA_JSON_REPAIR_PROMPT},
        ]
        repair_response = await llm_service.chat_async(
            model_id=model_id,
            messages=repair_messages,
            temperature=0.1,
            max_tokens=4096,
            **request_kwargs,
        )
        repair_raw = str(repair_response.content or '')
        repair_reasoning = str(getattr(repair_response, 'reasoning_content', '') or '')
        repair_parsed = self._parse_llm_response(repair_raw)
        return (
            repair_parsed,
            repair_raw or raw_content,
            repair_reasoning or reasoning_content,
        )

    def _build_chat_messages(
        self,
        *,
        db_type: str,
        canonical_types_str: str,
        user_description: str,
        conversation_history: List[Any],
        current_schema: Optional[Dict[str, Any]],
        use_function_calling: bool,
        attachments: Optional[List[Dict[str, Any]]] = None,
    ) -> List[Dict[str, Any]]:
        from ai_platform.providers.base import LLMMessage

        prompt_template = (
            TEXT_TO_SCHEMA_SYSTEM_PROMPT_FC
            if use_function_calling
            else TEXT_TO_SCHEMA_SYSTEM_PROMPT
        )
        system_prompt = prompt_template.format(
            db_type=db_type,
            canonical_types=canonical_types_str,
        )
        if current_schema:
            system_prompt += TEXT_TO_SCHEMA_REVISION_CONTEXT.format(
                current_schema=json.dumps(current_schema, ensure_ascii=False, indent=2),
            )

        messages: List[Dict[str, Any]] = [{'role': 'system', 'content': system_prompt}]

        for item in conversation_history:
            if not isinstance(item, dict):
                continue
            role = str(item.get('role', '')).strip()
            content = str(item.get('content', '')).strip()
            if role in ('user', 'assistant') and content:
                messages.append({'role': role, 'content': content})

        user_content = LLMMessage.create_multimodal_content(
            user_description,
            attachments or [],
        )
        if not user_content:
            user_content = user_description or '请根据附件内容设计数据库表结构。'

        messages.append({'role': 'user', 'content': user_content})
        return messages

    def _parse_llm_response(self, content: str) -> Optional[Dict[str, Any]]:
        if not content:
            return None

        try:
            data = json.loads(content.strip())
            return data if isinstance(data, dict) else None
        except json.JSONDecodeError:
            pass

        json_match = re.search(r'```(?:json)?\s*([\s\S]*?)\s*```', content)
        if json_match:
            try:
                data = json.loads(json_match.group(1).strip())
                return data if isinstance(data, dict) else None
            except json.JSONDecodeError:
                pass

        brace_match = re.search(r'\{[\s\S]*\}', content)
        if brace_match:
            try:
                data = json.loads(brace_match.group(0))
                return data if isinstance(data, dict) else None
            except json.JSONDecodeError:
                pass

        logger.warning('TextToSchemaNode - 无法解析 LLM 响应: %s', content[:500])
        return None

    def _normalize_result(self, llm_result: Dict[str, Any]) -> Dict[str, Any]:
        thought = llm_result.get('thought', '')
        main_table = llm_result.get('main_table')
        if not isinstance(main_table, dict):
            return {'success': False, 'error': '主表结构缺失或格式无效'}

        main_name = self._normalize_identifier(main_table.get('table_name', ''), 'table')
        if not main_name:
            return {'success': False, 'error': '主表名无效，请使用 snake_case 英文'}

        main_fields, field_error = self._normalize_fields(main_table.get('fields', []))
        if field_error:
            return {'success': False, 'error': field_error}

        result: Dict[str, Any] = {
            'thought': thought,
            'main_table': {
                'table_name': main_name,
                'alias': (main_table.get('alias') or main_name).strip(),
                'fields': main_fields,
            },
            'sub_tables': [],
        }

        sub_tables = llm_result.get('sub_tables') or []
        if not isinstance(sub_tables, list):
            sub_tables = []

        for sub in sub_tables:
            if not isinstance(sub, dict):
                continue
            sub_name = self._normalize_identifier(sub.get('table_name', ''), 'table')
            if not sub_name:
                continue
            foreign_key = normalize_foreign_key_name(main_name)
            sub_fields, sub_field_error = self._normalize_fields(
                sub.get('fields', []),
                exclude_names={foreign_key},
            )
            if sub_field_error:
                return {'success': False, 'error': f'从表 {sub_name}: {sub_field_error}'}

            relation_type = sub.get('relation_type', 'one-to-many')
            if relation_type not in ('one-to-many', 'one-to-one'):
                relation_type = 'one-to-many'

            sub_entry = {
                'table_name': sub_name,
                'alias': (sub.get('alias') or sub_name).strip(),
                'foreign_key': foreign_key,
                'relation_type': relation_type,
                'fields': sub_fields,
            }
            result['sub_tables'].append(sub_entry)

        return {'success': True, 'data': result}

    def _normalize_identifier(self, value: str, kind: str) -> str:
        if not value:
            return ''
        name = str(value).strip().lower()
        name = re.sub(r'[^a-z0-9_]', '_', name)
        name = re.sub(r'_+', '_', name).strip('_')
        if not name:
            return ''
        if kind == 'table':
            if not re.match(r'^[a-z][a-z0-9_]*$', name):
                return ''
        else:
            if not re.match(r'^[a-z][a-z0-9_]*$', name):
                return ''
        return name

    def _normalize_fields(
        self,
        fields: List[Any],
        *,
        exclude_names: Optional[set[str]] = None,
    ) -> tuple[List[Dict[str, Any]], Optional[str]]:
        if not isinstance(fields, list) or not fields:
            return [], '字段列表不能为空'

        normalized: List[Dict[str, Any]] = []
        seen = set()
        excluded = exclude_names or set()
        system_names = {
            'id', 'is_deleted', 'sort',
            'sys_create_datetime', 'sys_update_datetime',
            'sys_creator_id', 'sys_modifier_id', 'sys_dept_id',
        }

        for raw in fields:
            if not isinstance(raw, dict):
                continue
            name = self._normalize_identifier(raw.get('name', ''), 'field')
            if not name:
                return [], '存在无效字段名'
            if name in system_names or name in excluded:
                continue
            if name in seen:
                continue
            seen.add(name)

            field_type = str(raw.get('type', 'varchar')).lower().strip()
            if field_type not in CANONICAL_TYPES:
                field_type = 'varchar'

            item: Dict[str, Any] = {
                'name': name,
                'type': field_type,
                'comment': sanitize_field_comment(
                    str(raw.get('comment', name)).strip() or name,
                    fallback=name,
                ),
                'nullable': bool(raw.get('nullable', True)),
                'isPrimaryKey': False,
            }

            if field_type in ('varchar', 'char'):
                try:
                    item['maxLength'] = int(raw.get('maxLength', 255))
                except (TypeError, ValueError):
                    item['maxLength'] = 255
            elif field_type in ('decimal', 'numeric'):
                try:
                    item['precision'] = int(raw.get('precision', 10))
                except (TypeError, ValueError):
                    item['precision'] = 10
                try:
                    item['scale'] = int(raw.get('scale', 2))
                except (TypeError, ValueError):
                    item['scale'] = 2

            normalized.append(item)

        if not normalized:
            return [], '至少需要一个有效业务字段'
        return normalized, None
