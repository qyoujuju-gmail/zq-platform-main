"""
Text-to-SQL 节点

将自然语言转换为 SQL 查询并执行，支持流式输出和图表推荐
"""
import json
import logging
import re
import time
from dataclasses import dataclass
from typing import Any, AsyncGenerator, Dict, Generator, List, Optional, Tuple

import sqlparse

from ai_platform.utils.script_ai_stream_utils import (
    CHANNEL_SEPARATION_GUIDE,
    build_current_file_user_message,
    build_patch_edit_guide,
    build_script_stream_display_content,
    extract_named_code_from_stream_buffer,
    extract_partial_stream_display_for_script_edit,
    sanitize_script_ai_conversation_history,
    sanitize_speech_channel,
)
from ai_platform.utils.script_patch_utils import normalize_edit_mode, resolve_script_edit

from ..base import BaseNode, NodeContext, NodeResult
from ..registry import NodeRegistry

logger = logging.getLogger(__name__)


_SQL_CODE_INTENT_PATTERNS = [
    re.compile(
        r'(生成|创建|编写|写一个|写个|帮我写|帮我生成|修改|更新|替换|优化|重写|查询|统计|汇总)',
        re.IGNORECASE,
    ),
    re.compile(r'\b(select|insert|update|delete|generate|write|modify|sql)\b', re.IGNORECASE),
]

_SQL_CHAT_INTENT_PATTERNS = [
    re.compile(r'^(你|您)?(能|会|可以)(做|干|帮)?什么', re.IGNORECASE),
    re.compile(r'^(你|您)是谁', re.IGNORECASE),
    re.compile(r'^(如何|怎么|怎样)(使用|用|操作)', re.IGNORECASE),
    re.compile(r'^(介绍|说明|解释)(一下)?', re.IGNORECASE),
    re.compile(r'^什么(是|叫)', re.IGNORECASE),
    re.compile(r'(有什么|有哪些)(表|字段|功能|能力)', re.IGNORECASE),
    re.compile(r'^(help|what can you|who are you|how do i use|how to use)\b', re.IGNORECASE),
]


def detect_sql_user_intent(user_question: str) -> str:
    text = (user_question or '').strip()
    if not text:
        return 'unknown'
    for pattern in _SQL_CODE_INTENT_PATTERNS:
        if pattern.search(text):
            return 'code'
    for pattern in _SQL_CHAT_INTENT_PATTERNS:
        if pattern.search(text):
            return 'chat'
    return 'unknown'


def normalize_sql_intent(raw: Any) -> Optional[str]:
    if raw is None:
        return None
    value = str(raw).strip().lower()
    if value in ('chat', 'code'):
        return value
    return None


def resolve_sql_response_intent(user_question: str, llm_result: Dict[str, Any]) -> str:
    rule_intent = detect_sql_user_intent(user_question)
    if rule_intent == 'chat':
        return 'chat'
    if rule_intent == 'code':
        return 'code'

    llm_intent = normalize_sql_intent(llm_result.get('intent'))
    sql = str(llm_result.get('sql', '') or '').strip()
    replacements = llm_result.get('replacements') or []
    edit_mode = normalize_edit_mode(llm_result.get('edit_mode'))

    if edit_mode == 'replace' and replacements:
        return 'code'
    if llm_intent == 'chat':
        return 'chat'
    if llm_intent == 'code':
        return 'code' if sql else 'chat'
    return 'code' if sql else 'chat'


SQL_INTENT_GUIDE = """
## 意图识别（必须遵守）
- **chat**：用户仅在咨询表结构、语法、如何使用助手，不要求生成或修改 SQL。
  此时 intent=chat，sql 留空，仅用 thought 自然语言回答。
- **code**：用户明确要求生成、修改、重写 SQL。
  此时 intent=code，按 edit_mode 输出修改（局部 replace 或整份 write）。
"""


def build_sql_intent_hint(user_question: str) -> str:
    rule_intent = detect_sql_user_intent(user_question)
    if rule_intent == 'chat':
        return (
            '【本轮意图判定：chat】用户似乎在咨询或提问，请 intent=chat，'
            'sql 留空，仅用 thought 自然语言回答，不要输出 SQL。'
        )
    if rule_intent == 'code':
        return (
            '【本轮意图判定：code】用户要求生成或修改 SQL，请 intent=code；'
            '局部改动用 edit_mode=replace + replacements，从零/重写用 edit_mode=write + sql。'
        )
    return (
        '【本轮意图判定：unknown】请先判断用户是要咨询（chat）还是要写/改 SQL（code），'
        '再设置 intent；咨询时不要输出 sql。'
    )


@dataclass
class TextToSqlStreamEvent:
    """Text-to-SQL 流式输出事件"""
    event_type: str = ''  # thought, sql_chunk, sql_complete, executing, result
    content: str = ''
    is_finished: bool = False
    data: Any = None


# Text-to-SQL Function Calling 版 System Prompt（简化版）
TEXT_TO_SQL_SYSTEM_PROMPT_FC = """你是一个专业的数据分析助手，擅长将自然语言转换为 SQL 查询。

## 数据库信息
数据库类型: {db_type}
当前日期: {current_date}

## 可用的表结构
{schema_context}

## 任务要求
1. 根据用户问题生成准确的 SQL 查询
2. 只生成 SELECT 语句，禁止生成 INSERT/UPDATE/DELETE/DROP 等修改语句
3. 使用表的注释理解业务含义
4. 添加必要的 WHERE 条件和 ORDER BY
5. 如果表结构中包含 schema 信息，SQL 中的表名必须使用完整格式：schema.table_name

## 注意事项
- SQL 必须是有效的 {db_type} 语法
- 避免使用 SELECT *，明确指定需要的字段
- 对于大数据量查询，添加 LIMIT 限制
- 使用 DISTINCT 时，ORDER BY 的列必须出现在 SELECT 列表中

请使用 generate_sql 函数返回结果。
"""

# Text-to-SQL 专用 System Prompt（原有版本，作为 fallback）
TEXT_TO_SQL_SYSTEM_PROMPT = """你是一个专业的数据分析助手，擅长将自然语言转换为 SQL 查询。

## 数据库信息
数据库类型: {db_type}
当前日期: {current_date}

## 可用的表结构
{schema_context}

## 任务要求
1. 根据用户问题生成准确的 SQL 查询
2. 只生成 SELECT 语句，禁止生成 INSERT/UPDATE/DELETE/DROP 等修改语句
3. 使用表的注释理解业务含义
4. 添加必要的 WHERE 条件和 ORDER BY
5. 如果表结构中包含 schema 信息，SQL 中的表名必须使用完整格式：schema.table_name
6. 如果需要，推荐最合适的图表类型

## 输出格式
严格按照以下 JSON 格式输出，不要输出其他内容：
{{
  "intent": "chat|code",
  "thought": "对用户的自然语言说明（禁止写 SQL）",
  "edit_mode": "replace|write",
  "replacements": [{{"old_string": "...", "new_string": "..."}}],
  "sql": "edit_mode=write 时的完整 SQL；replace/chat 时留空",
  "chart_type": "bar|line|pie|scatter|radar|table|none",
  "chart_config": {{
    "x_field": "X轴字段名（用于 bar/line/scatter）",
    "y_field": "Y轴字段名（用于 scatter）",
    "series_fields": ["系列字段1", "系列字段2"],
    "name_field": "名称字段（用于 pie）",
    "value_field": "数值字段（用于 pie/gauge）",
    "title": "图表标题"
  }}
}}

intent=chat 时 edit_mode/replacements/sql 留空；局部修改优先 edit_mode=replace。

## 图表类型选择指南
- bar（柱状图）: 分类对比，如各部门销售额
- line（折线图）: 时间趋势，如每日销售额变化
- pie（饼图）: 占比分析，如各类别占比
- scatter（散点图）: 分布分析，如价格与销量关系
- radar（雷达图）: 多维对比，如产品多指标评分
- table（表格）: 详细数据展示
- none（无图表）: 不适合可视化的数据

## 注意事项
- SQL 必须是有效的 {db_type} 语法
- 避免使用 SELECT *，明确指定需要的字段
- 对于大数据量查询，添加 LIMIT 限制
- 时间字段使用标准格式
- 使用 DISTINCT 时，ORDER BY 的列必须出现在 SELECT 列表中
- 如需去重并排序，考虑使用子查询或窗口函数
"""

TEXT_TO_SQL_EXECUTE_SYSTEM_PROMPT_FC = """你是一个专业的数据库助手，擅长将自然语言转换为可执行的 SQL 语句。

## 数据库信息
数据库类型: {db_type}
当前日期: {current_date}

## 可用的表结构
{schema_context}

## 任务要求
1. 根据用户问题生成准确的 SQL 语句
2. 可生成 SELECT、INSERT、UPDATE、DELETE 语句
3. 禁止生成 DROP/TRUNCATE/ALTER/CREATE/GRANT 等 DDL 或管理语句
4. UPDATE 和 DELETE 必须包含 WHERE 条件，防止误操作全表
5. 优先使用命名参数占位符 :param_name，便于流程节点传参
6. 如果表结构中包含 schema 信息，SQL 中的表名必须使用完整格式：schema.table_name

## 注意事项
- SQL 必须是有效的 {db_type} 语法
- 单条语句，不要输出多条以分号分隔的 SQL
- INSERT 需明确列名与值
- UPDATE 只修改必要字段

请使用 generate_sql 函数返回结果。
"""

TEXT_TO_SQL_EXECUTE_SYSTEM_PROMPT = """你是一个专业的数据库助手，擅长将自然语言转换为可执行的 SQL 语句。

## 数据库信息
数据库类型: {db_type}
当前日期: {current_date}

## 可用的表结构
{schema_context}

## 任务要求
1. 根据用户问题生成准确的 SQL 语句
2. 可生成 SELECT、INSERT、UPDATE、DELETE 语句
3. 禁止生成 DROP/TRUNCATE/ALTER/CREATE/GRANT 等 DDL 或管理语句
4. UPDATE 和 DELETE 必须包含 WHERE 条件，防止误操作全表
5. 优先使用命名参数占位符 :param_name

## 输出格式
严格按照以下 JSON 格式输出，不要输出其他内容：
{{
  "intent": "chat|code",
  "thought": "对用户的自然语言说明（禁止写 SQL）",
  "edit_mode": "replace|write",
  "replacements": [{{"old_string": "...", "new_string": "..."}}],
  "sql": "edit_mode=write 时的完整 SQL；replace/chat 时留空"
}}

intent=chat 时 edit_mode/replacements/sql 留空；局部修改优先 edit_mode=replace。

## 注意事项
- SQL 必须是有效的 {db_type} 语法
- 单条语句，不要输出多条以分号分隔的 SQL
"""

VALID_SQL_TYPES = frozenset({'query', 'execute'})

SQL_FORBIDDEN_KEYWORDS = (
    'DROP', 'TRUNCATE', 'ALTER', 'CREATE', 'GRANT', 'REVOKE', 'EXEC', 'EXECUTE',
)

SQL_QUERY_START_KEYWORDS = ('SELECT', 'WITH')
SQL_EXECUTE_START_KEYWORDS = ('SELECT', 'WITH', 'INSERT', 'UPDATE', 'DELETE')


def resolve_sql_type(raw: Any) -> str:
    value = str(raw or 'query').strip().lower()
    return value if value in VALID_SQL_TYPES else 'query'


def build_text_to_sql_tool(sql_type: str = 'query') -> Dict[str, Any]:
    if sql_type == 'execute':
        sql_description = (
            'edit_mode=write 时必填完整 SQL，允许 SELECT/INSERT/UPDATE/DELETE；'
            'UPDATE/DELETE 必须包含 WHERE；'
            '如果表结构中包含 schema 信息，表名必须使用 schema.table_name 格式；'
            'edit_mode=replace 时留空（可附兜底全文）；intent=chat 时留空'
        )
    else:
        sql_description = (
            'edit_mode=write 时必填完整 SELECT SQL，必须格式化；'
            '如果表结构中包含 schema 信息，SQL 中的表名必须使用完整格式：schema.table_name；'
            'edit_mode=replace 时留空（可附兜底全文）；intent=chat 时留空'
        )
    return {
        'name': 'generate_sql',
        'description': '识别用户意图并生成回复；intent=code 时按 edit_mode 局部替换或整份写入 SQL',
        'parameters': {
            'type': 'object',
            'properties': {
                'intent': {
                    'type': 'string',
                    'enum': ['chat', 'code'],
                    'description': 'chat=纯问答咨询；code=生成或修改 SQL',
                },
                'thought': {
                    'type': 'string',
                    'description': '对用户的自然语言说明，禁止 SQL；chat 时为完整回答，code 时一两句即可',
                },
                'edit_mode': {
                    'type': 'string',
                    'enum': ['replace', 'write'],
                    'description': 'code 时必填：replace=局部替换；write=整份写入',
                },
                'replacements': {
                    'type': 'array',
                    'description': 'edit_mode=replace 时必填，按顺序应用的唯一精确替换',
                    'items': {
                        'type': 'object',
                        'properties': {
                            'old_string': {
                                'type': 'string',
                                'description': '当前 SQL 中唯一出现的原文',
                            },
                            'new_string': {
                                'type': 'string',
                                'description': '替换后的文本',
                            },
                        },
                        'required': ['old_string', 'new_string'],
                    },
                },
                'sql': {
                    'type': 'string',
                    'description': sql_description,
                },
            },
            'required': ['intent', 'thought'],
        },
    }


def get_sql_validation_error_message(sql_type: str = 'query') -> str:
    if sql_type == 'execute':
        return (
            '生成的 SQL 不安全或不符合执行模式要求'
            '（允许 SELECT/INSERT/UPDATE/DELETE，UPDATE/DELETE 须含 WHERE）'
        )
    return '生成的 SQL 不安全或不是 SELECT 语句'


def dml_requires_where_clause(sql_upper: str) -> bool:
    """判断 UPDATE/DELETE 是否必须附带 WHERE（含 WITH ... UPDATE/DELETE）。"""
    stripped = strip_leading_sql_comments(sql_upper).strip().upper()
    if stripped.startswith('UPDATE') or stripped.startswith('DELETE'):
        return True
    if re.search(r'\)\s*(UPDATE|DELETE)\b', stripped):
        return True
    return False


def clean_sql_markdown(sql: str) -> str:
    sql_cleaned = (sql or '').strip()
    if sql_cleaned.startswith('```'):
        lines = sql_cleaned.split('\n')
        if lines:
            lines = lines[1:]
        if lines and lines[-1].strip() == '```':
            lines = lines[:-1]
        sql_cleaned = '\n'.join(lines).strip()
    return sql_cleaned


def strip_leading_sql_comments(sql: str) -> str:
    """跳过开头的空白与 SQL 注释，定位首条有效语句（用于类型校验）。"""
    text = sql or ''
    while True:
        text = text.lstrip()
        if not text:
            return ''
        if text.startswith('--'):
            newline = text.find('\n')
            if newline == -1:
                return ''
            text = text[newline + 1:]
            continue
        if text.startswith('/*'):
            end = text.find('*/')
            if end == -1:
                return text
            text = text[end + 2:]
            continue
        break
    return text


def contains_multiple_sql_statements(sql: str) -> bool:
    """检测是否包含多条 SQL 语句（忽略注释与字符串字面量中的分号）。"""
    text = sql or ''
    i = 0
    n = len(text)
    in_single = False
    in_double = False
    seen_content = False

    while i < n:
        ch = text[i]

        if not in_single and not in_double:
            if ch == '-' and i + 1 < n and text[i + 1] == '-':
                i += 2
                while i < n and text[i] != '\n':
                    i += 1
                continue
            if ch == '/' and i + 1 < n and text[i + 1] == '*':
                i += 2
                while i + 1 < n and not (text[i] == '*' and text[i + 1] == '/'):
                    i += 1
                i = min(i + 2, n)
                continue

        if ch == "'" and not in_double:
            if in_single and i + 1 < n and text[i + 1] == "'":
                i += 2
                seen_content = True
                continue
            in_single = not in_single
            seen_content = True
            i += 1
            continue

        if ch == '"' and not in_single:
            if in_double and i + 1 < n and text[i + 1] == '"':
                i += 2
                seen_content = True
                continue
            in_double = not in_double
            seen_content = True
            i += 1
            continue

        if in_single or in_double:
            seen_content = True
            i += 1
            continue

        if ch == ';':
            if seen_content:
                rest = strip_leading_sql_comments(text[i + 1:]).strip()
                if rest:
                    return True
                seen_content = False
            i += 1
            continue

        if not ch.isspace():
            seen_content = True
        i += 1

    return False


def validate_generated_sql(sql: str, sql_type: str = 'query') -> bool:
    """校验 AI 生成的 SQL（query=只读查询，execute=允许 DML）"""
    sql_type = resolve_sql_type(sql_type)
    sql_cleaned = clean_sql_markdown(sql)
    if not sql_cleaned:
        logger.warning('SQL 验证失败: SQL 为空')
        return False

    sql_statement = strip_leading_sql_comments(sql_cleaned)
    sql_upper = sql_statement.upper().strip()
    allowed_starts = (
        SQL_EXECUTE_START_KEYWORDS
        if sql_type == 'execute'
        else SQL_QUERY_START_KEYWORDS
    )
    if not any(sql_upper.startswith(keyword) for keyword in allowed_starts):
        logger.warning(
            'SQL 验证失败: 语句类型不允许, sql_type=%s, SQL 开头: %s',
            sql_type,
            sql_cleaned[:50],
        )
        return False

    sql_upper_full = sql_cleaned.upper()
    forbidden_keywords = list(SQL_FORBIDDEN_KEYWORDS)
    if sql_type == 'query':
        forbidden_keywords.extend(['INSERT', 'UPDATE', 'DELETE'])

    for keyword in forbidden_keywords:
        if re.search(rf'\b{keyword}\b', sql_upper_full):
            logger.warning(
                'SQL 验证失败: 包含禁止关键字 %s, SQL: %s',
                keyword,
                sql_cleaned[:200],
            )
            return False

    if sql_type == 'execute' and dml_requires_where_clause(sql_upper_full):
        if not re.search(r'\bWHERE\b', sql_upper_full):
            logger.warning('SQL 验证失败: UPDATE/DELETE 缺少 WHERE 条件')
            return False

    if contains_multiple_sql_statements(sql_cleaned):
        logger.warning(
            'SQL 验证失败: 包含多条语句, SQL: %s',
            sql_cleaned[:200],
        )
        return False

    return True


def serialize_db_value(value: Any) -> Any:
    """将数据库值转换为可 JSON 序列化的格式"""
    from datetime import date, datetime
    from decimal import Decimal
    from uuid import UUID
    
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, UUID):
        return str(value)
    if isinstance(value, bytes):
        return value.decode('utf-8', errors='replace')
    if isinstance(value, (list, tuple)):
        return [serialize_db_value(v) for v in value]
    if isinstance(value, dict):
        return {k: serialize_db_value(v) for k, v in value.items()}
    return value


@NodeRegistry.register
class TextToSqlNode(BaseNode):
    """
    Text-to-SQL 节点
    
    将自然语言转换为 SQL 查询并执行
    """
    
    node_type = 'text_to_sql'
    node_name = 'Text-to-SQL'
    node_category = 'data'
    node_icon = 'database-zap'
    node_description = '将自然语言转换为 SQL 查询并执行，支持图表推荐'
    
    inputs = [
        {
            'name': 'user_question',
            'type': 'string',
            'description': '用户的自然语言问题',
        },
    ]
    
    outputs = [
        {
            'name': 'text_to_sql_result_sql',
            'type': 'string',
            'description': '生成的 SQL 语句',
        },
        {
            'name': 'text_to_sql_result_thought',
            'type': 'string',
            'description': 'SQL 生成思路',
        },
    ]
    
    def execute(self, context: NodeContext) -> NodeResult:
        """执行 Text-to-SQL（同步方法）"""
        import asyncio
        
        loop = asyncio.get_event_loop()
        if loop.is_running():
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor() as executor:
                future = executor.submit(asyncio.run, self.execute_async(context))
                return future.result()
        else:
            return loop.run_until_complete(self.execute_async(context))

    def _build_chat_messages(
        self,
        *,
        db_type: str,
        schema_context: str,
        user_question: str,
        conversation_history: Optional[List[Dict[str, str]]] = None,
        current_sql: str = '',
        use_function_calling: bool = True,
        sql_type: str = 'query',
    ) -> List[Dict[str, str]]:
        """构建 LLM 对话消息（支持多轮历史与当前 SQL 上下文）"""
        from datetime import datetime

        if sql_type == 'execute':
            prompt_template = (
                TEXT_TO_SQL_EXECUTE_SYSTEM_PROMPT_FC
                if use_function_calling
                else TEXT_TO_SQL_EXECUTE_SYSTEM_PROMPT
            )
        else:
            prompt_template = (
                TEXT_TO_SQL_SYSTEM_PROMPT_FC
                if use_function_calling
                else TEXT_TO_SQL_SYSTEM_PROMPT
            )
        system_content = prompt_template.format(
            db_type=db_type,
            current_date=datetime.now().strftime('%Y-%m-%d'),
            schema_context=schema_context,
        )
        system_content = '\n\n'.join(
            part
            for part in (
                system_content,
                SQL_INTENT_GUIDE,
                CHANNEL_SEPARATION_GUIDE,
                build_patch_edit_guide(code_field='sql', file_label='current_sql'),
                build_sql_intent_hint(user_question),
            )
            if part
        )

        messages: List[Dict[str, str]] = [
            {'role': 'system', 'content': system_content},
        ]
        for item in sanitize_script_ai_conversation_history(conversation_history):
            role = item.get('role')
            content = str(item.get('content', '') or '').strip()
            if role in ('user', 'assistant') and content:
                messages.append({'role': role, 'content': content})

        messages.append({
            'role': 'user',
            'content': build_current_file_user_message(
                user_question,
                current_sql,
                file_label='current_sql',
                empty_hint='请 edit_mode=write，从零生成完整 SQL。',
            ),
        })
        return messages

    async def stream_events_async(
        self,
        context: NodeContext,
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """异步流式生成 SQL，产出 thought / complete / error 事件"""
        try:
            user_question = str(self.config.get('user_question', '') or '').strip()
            db_config = self.config.get('db_config') or {}
            db_connection = db_config.get('dbName', 'default')
            schema_name = db_config.get('schema', 'public')
            model_id = str(self.config.get('model_id', '') or '').strip()
            selected_tables = self.config.get('selected_tables', [])
            table_relations = self.config.get('table_relations', [])
            include_relations = self.config.get('include_table_relations', True)
            conversation_history = self.config.get('conversation_history') or []
            current_sql = str(self.config.get('current_sql', '') or '')
            enable_thinking = bool(self.config.get('enable_thinking', True))
            sql_type = resolve_sql_type(self.config.get('sql_type'))

            if user_question:
                user_question = context.resolve_template(user_question)

            if not user_question:
                yield {'type': 'error', 'message': '请输入要查询的问题'}
                return

            if not model_id:
                yield {'type': 'error', 'message': '请选择 LLM 模型'}
                return

            yield {'type': 'thought', 'content': '正在获取数据库表结构...'}

            schema_context = await self._get_schema_context(
                db_connection,
                schema_name,
                selected_tables,
                include_relations,
                table_relations,
            )
            if not schema_context:
                yield {
                    'type': 'error',
                    'message': f'无法获取数据库 {db_connection} 的表结构信息',
                }
                return

            yield {'type': 'thought', 'content': '正在分析问题并生成 SQL...'}

            from ai_platform.services.llm_service import LLMService
            from ai_platform.utils.llm_attachment_utils import (
                build_thinking_request_kwargs,
                resolve_model_capabilities,
                should_use_function_calling,
            )

            db_type = await self._get_db_type(db_connection)
            llm_service = LLMService(context.db_session)
            model_caps = await resolve_model_capabilities(context.db_session, model_id)
            use_function_calling = should_use_function_calling(model_caps)
            thinking_kwargs = build_thinking_request_kwargs(
                model_caps.get('provider_type', ''),
                enable_thinking=enable_thinking,
            )

            messages = self._build_chat_messages(
                db_type=db_type,
                schema_context=schema_context,
                user_question=user_question,
                conversation_history=conversation_history,
                current_sql=current_sql,
                use_function_calling=use_function_calling,
                sql_type=sql_type,
            )

            reasoning_content = ''
            llm_result: Optional[Dict[str, Any]] = None
            accumulated_content = ''

            if use_function_calling:
                try:
                    response = await llm_service.chat_async(
                        model_id=model_id,
                        messages=messages,
                        temperature=0.1,
                        max_tokens=2048,
                        tools=[build_text_to_sql_tool(sql_type)],
                        tool_choice='required',
                        **thinking_kwargs,
                    )
                    if getattr(response, 'reasoning_content', None):
                        reasoning_content = str(response.reasoning_content or '')
                        if reasoning_content:
                            yield {'type': 'thought', 'content': reasoning_content}
                    if response.tool_calls:
                        tool_call = response.tool_calls[0]
                        if tool_call.name == 'generate_sql':
                            arguments = tool_call.arguments
                            if isinstance(arguments, str):
                                llm_result = json.loads(arguments)
                            else:
                                llm_result = arguments
                except Exception as fc_error:
                    logger.warning(
                        'TextToSqlNode stream - Function Calling 失败: %s',
                        fc_error,
                    )

            if not llm_result:
                fallback_messages = self._build_chat_messages(
                    db_type=db_type,
                    schema_context=schema_context,
                    user_question=user_question,
                    conversation_history=conversation_history,
                    current_sql=current_sql,
                    use_function_calling=False,
                    sql_type=sql_type,
                )
                async for chunk in llm_service.chat_stream(
                    model_id=model_id,
                    messages=fallback_messages,
                    temperature=0.1,
                    max_tokens=2048,
                    **thinking_kwargs,
                ):
                    if enable_thinking and chunk.reasoning_content:
                        reasoning_content += chunk.reasoning_content
                        yield {'type': 'thought', 'content': reasoning_content}
                    if chunk.content:
                        accumulated_content += chunk.content
                        display = extract_partial_stream_display_for_script_edit(
                            accumulated_content,
                            code_key='sql',
                            thought_key='thought',
                            language='sql',
                        )
                        if display:
                            yield {'type': 'content', 'content': display}

                llm_result = self._parse_llm_response(accumulated_content)

            if not llm_result:
                yield {'type': 'error', 'message': 'LLM 响应解析失败，请重试'}
                return

            thought = sanitize_speech_channel(
                str(llm_result.get('thought', '') or '').strip(),
            )

            llm_result_for_intent = dict(llm_result)
            fallback_sql = clean_sql_markdown(str(llm_result.get('sql', '') or '').strip())
            if not fallback_sql and accumulated_content.strip():
                recovered = extract_named_code_from_stream_buffer(accumulated_content, 'sql')
                if recovered:
                    fallback_sql = clean_sql_markdown(recovered)
            if fallback_sql:
                llm_result_for_intent['sql'] = fallback_sql
                if not normalize_sql_intent(llm_result.get('intent')):
                    llm_result_for_intent['intent'] = 'code'
            else:
                llm_result_for_intent['sql'] = ''

            intent = resolve_sql_response_intent(user_question, llm_result_for_intent)

            if not thought:
                thought = (
                    '已按需求更新 SQL。'
                    if intent == 'code'
                    else sanitize_speech_channel(reasoning_content)
                )

            edit_mode: Optional[str] = None
            replacements: List[Dict[str, str]] = []
            sql = ''

            if intent == 'code':
                edit_result = resolve_script_edit(
                    current_sql,
                    llm_result_for_intent,
                    intent='code',
                    document_key='sql',
                )
                if not edit_result.ok:
                    intent = 'chat'
                    patch_error = edit_result.error or 'SQL 修改应用失败，请重试'
                    thought = f'{thought}\n\n（{patch_error}）' if thought else patch_error
                    stream_display = thought
                else:
                    sql = clean_sql_markdown(edit_result.document)
                    edit_mode = edit_result.edit_mode
                    replacements = edit_result.replacements

                    if edit_result.edit_mode == 'replace':
                        patch_count = len(replacements)
                        stream_display = '\n\n'.join(
                            part
                            for part in (
                                thought,
                                f'已应用 {patch_count} 处局部修改。',
                            )
                            if part
                        )
                    else:
                        stream_display = build_script_stream_display_content(
                            thought,
                            sql,
                            'sql',
                        )
            else:
                stream_display = thought

            if stream_display:
                yield {'type': 'content', 'content': stream_display}

            if intent == 'chat':
                yield {
                    'type': 'complete',
                    'intent': 'chat',
                    'thought': thought or '请问有什么可以帮您的？如需生成 SQL，请描述具体需求。',
                    'reasoning': reasoning_content,
                    'sql': '',
                    'params': [],
                    'edit_mode': None,
                    'replacements': [],
                }
                return

            if not sql:
                yield {
                    'type': 'complete',
                    'intent': 'chat',
                    'thought': thought or '未能生成有效 SQL，请补充需求描述。',
                    'reasoning': reasoning_content,
                    'sql': '',
                    'params': [],
                    'edit_mode': None,
                    'replacements': [],
                }
                return

            if not self._validate_sql(sql, sql_type):
                yield {
                    'type': 'complete',
                    'intent': 'chat',
                    'thought': thought or get_sql_validation_error_message(sql_type),
                    'reasoning': reasoning_content,
                    'sql': '',
                    'params': [],
                    'edit_mode': None,
                    'replacements': [],
                }
                return

            sql = self._format_sql(sql)
            yield {
                'type': 'complete',
                'intent': 'code',
                'thought': thought,
                'reasoning': reasoning_content,
                'sql': sql,
                'edit_mode': edit_mode,
                'replacements': replacements,
            }
        except Exception as exc:
            logger.exception('TextToSqlNode 流式执行失败: %s', exc)
            yield {'type': 'error', 'message': f'节点执行失败: {str(exc)}'}
    
    async def execute_async(self, context: NodeContext) -> NodeResult:
        """异步执行 Text-to-SQL（复用 stream 路径，确保 intent/patch 一致）"""
        start_time = time.time()
        output_variable = str(
            (self.config or {}).get('output_variable', 'text_to_sql_result') or 'text_to_sql_result'
        )

        try:
            final: Optional[Dict[str, Any]] = None
            async for event in self.stream_events_async(context):
                if event.get('type') == 'error':
                    return NodeResult(
                        success=False,
                        error=event.get('message', '生成失败'),
                        elapsed_time=int((time.time() - start_time) * 1000),
                    )
                if event.get('type') == 'complete':
                    final = event

            if not final:
                return NodeResult(
                    success=False,
                    error='未收到生成结果',
                    elapsed_time=int((time.time() - start_time) * 1000),
                )

            sql = str(final.get('sql', '') or '').strip()
            thought = str(final.get('thought', '') or '').strip()
            intent = str(final.get('intent', '') or '').strip().lower() or (
                'code' if sql else 'chat'
            )
            result_data = {
                'sql': sql,
                'thought': thought,
                'intent': intent,
                'edit_mode': final.get('edit_mode'),
                'replacements': final.get('replacements') or [],
            }
            elapsed_time = int((time.time() - start_time) * 1000)

            # Align with stream_events_async: chat / empty SQL is a soft success
            if intent == 'chat' or not sql:
                return NodeResult(
                    success=True,
                    output=result_data,
                    output_variables={
                        f'{output_variable}_sql': '',
                        f'{output_variable}_thought': thought,
                    },
                    elapsed_time=elapsed_time,
                    metadata={
                        'thought': thought,
                        'intent': intent,
                        'suggested_next_node': 'db_sql',
                    },
                )

            return NodeResult(
                success=True,
                output=result_data,
                output_variables={
                    f'{output_variable}_sql': sql,
                    f'{output_variable}_thought': thought,
                },
                elapsed_time=elapsed_time,
                metadata={
                    'thought': thought,
                    'intent': result_data['intent'],
                    'edit_mode': result_data['edit_mode'],
                    'suggested_next_node': 'db_sql',
                },
            )
        except Exception as e:
            logger.exception(f'Text-to-SQL 节点执行失败: {e}')
            return NodeResult(
                success=False,
                error=str(e),
                elapsed_time=int((time.time() - start_time) * 1000),
            )
    
    def execute_stream(self, context: NodeContext) -> Generator[TextToSqlStreamEvent, None, NodeResult]:
        """
        流式执行 Text-to-SQL
        
        Yields:
            TextToSqlStreamEvent: 流式输出事件
            
        Returns:
            NodeResult: 最终执行结果
        """
        start_time = time.time()
        
        try:
            # 获取配置
            user_question = self.config.get('user_question', '')
            db_config = self.config.get('db_config') or {}
            db_connection = db_config.get('dbName', 'default')
            schema_name = db_config.get('schema', 'public')
            model_id = self.config.get('model_id', '')
            selected_tables = self.config.get('selected_tables', [])
            output_variable = self.config.get('output_variable', 'text_to_sql_result')
            include_relations = self.config.get('include_table_relations', True)
            sql_type = resolve_sql_type(self.config.get('sql_type'))
            current_sql = str(self.config.get('current_sql', '') or '')
            
            # 解析变量
            if user_question:
                user_question = context.resolve_template(user_question)
            
            if not user_question:
                yield TextToSqlStreamEvent(
                    event_type='error',
                    content='请输入要查询的问题',
                    is_finished=True,
                )
                return NodeResult(success=False, error='请输入要查询的问题')
            
            if not model_id:
                yield TextToSqlStreamEvent(
                    event_type='error',
                    content='请选择 LLM 模型',
                    is_finished=True,
                )
                return NodeResult(success=False, error='请选择 LLM 模型')
            
            # Step 1: 获取数据库 Schema
            yield TextToSqlStreamEvent(
                event_type='thought',
                content='正在获取数据库表结构...',
            )
            
            table_relations = self.config.get('table_relations', [])  # 手动指定的表关系
            
            import asyncio
            schema_context = asyncio.get_event_loop().run_until_complete(
                self._get_schema_context(
                    db_connection,
                    schema_name,
                    selected_tables,
                    include_relations,
                    table_relations
                )
            )
            
            if not schema_context:
                yield TextToSqlStreamEvent(
                    event_type='error',
                    content=f'无法获取数据库 {db_connection} 的表结构信息',
                    is_finished=True,
                )
                return NodeResult(
                    success=False,
                    error=f'无法获取数据库 {db_connection} 的表结构信息',
                )
            
            # Step 2: 调用 LLM 生成 SQL（流式）
            yield TextToSqlStreamEvent(
                event_type='thought',
                content='正在分析问题并生成 SQL...',
            )
            
            from datetime import datetime
            from ai_platform.services.llm_service import LLMService
            
            db_type = asyncio.get_event_loop().run_until_complete(
                self._get_db_type(db_connection)
            )
            
            llm_service = LLMService()
            accumulated_content = ''
            total_tokens = 0
            llm_result = None
            use_function_calling = self.config.get('use_function_calling', True)
            
            # 优先尝试 Function Calling
            if use_function_calling:
                try:
                    llm_result, total_tokens = yield from self._call_llm_with_function_calling(
                        llm_service,
                        model_id,
                        db_type,
                        schema_context,
                        user_question,
                        sql_type,
                        current_sql,
                    )
                    logger.info(f'Function Calling 成功: {llm_result}')
                except Exception as fc_error:
                    logger.warning(f'Function Calling 失败，回退到 JSON 解析模式: {fc_error}')
                    llm_result = None
            
            # Fallback: 使用原有的 JSON 解析方式
            if not llm_result:
                conversation_history = self.config.get('conversation_history') or []
                messages = self._build_chat_messages(
                    db_type=db_type,
                    schema_context=schema_context,
                    user_question=user_question,
                    conversation_history=conversation_history,
                    current_sql=current_sql,
                    use_function_calling=False,
                    sql_type=sql_type,
                )
                
                for chunk in llm_service.chat_stream_sync(
                    model_id=model_id,
                    messages=messages,
                    temperature=0.1,
                    max_tokens=2048,
                ):
                    accumulated_content += chunk.content
                    
                    if chunk.is_finished and chunk.total_tokens > 0:
                        total_tokens = chunk.total_tokens
                    
                    yield TextToSqlStreamEvent(
                        event_type='sql_chunk',
                        content=chunk.content,
                        is_finished=chunk.is_finished,
                    )
                
                # 解析 LLM 响应
                llm_result = self._parse_llm_response(accumulated_content)
                if not llm_result:
                    yield TextToSqlStreamEvent(
                        event_type='error',
                        content='LLM 响应解析失败',
                        is_finished=True,
                    )
                    return NodeResult(
                        success=False,
                        error='LLM 响应解析失败',
                        metadata={'raw_response': accumulated_content},
                    )
            
            thought = sanitize_speech_channel(
                str(llm_result.get('thought', '') or '').strip(),
            )
            llm_result_for_intent = dict(llm_result)
            fallback_sql = clean_sql_markdown(str(llm_result.get('sql', '') or '').strip())
            llm_result_for_intent['sql'] = fallback_sql

            intent = resolve_sql_response_intent(user_question, llm_result_for_intent)
            sql = ''
            edit_mode: Optional[str] = None
            replacements: List[Dict[str, str]] = []

            if intent == 'code':
                edit_result = resolve_script_edit(
                    current_sql,
                    llm_result_for_intent,
                    intent='code',
                    document_key='sql',
                )
                if not edit_result.ok:
                    intent = 'chat'
                    patch_error = edit_result.error or 'SQL 修改应用失败'
                    thought = f'{thought}\n\n（{patch_error}）' if thought else patch_error
                    sql = ''
                    edit_mode = None
                    replacements = []
                else:
                    sql = clean_sql_markdown(edit_result.document)
                    edit_mode = edit_result.edit_mode
                    replacements = edit_result.replacements
            else:
                sql = ''

            if intent == 'chat' or not sql:
                result_data = {
                    'sql': '',
                    'thought': thought or '请问有什么可以帮您的？如需生成 SQL，请描述具体需求。',
                    'intent': 'chat',
                    'edit_mode': None,
                    'replacements': [],
                }
                yield TextToSqlStreamEvent(
                    event_type='result',
                    content=result_data['thought'],
                    is_finished=True,
                    data=result_data,
                )
                return NodeResult(
                    success=True,
                    output=result_data,
                    output_variables={
                        f'{output_variable}_sql': '',
                        f'{output_variable}_thought': result_data['thought'],
                    },
                    tokens_used=total_tokens,
                    elapsed_time=int((time.time() - start_time) * 1000),
                    metadata={
                        'thought': result_data['thought'],
                        'intent': 'chat',
                        'suggested_next_node': 'db_sql',
                    },
                )

            yield TextToSqlStreamEvent(
                event_type='sql_complete',
                content=sql,
                data={'thought': thought, 'edit_mode': edit_mode},
            )
            
            # Step 3: 验证 SQL 安全性
            if not self._validate_sql(sql, sql_type):
                err = get_sql_validation_error_message(sql_type)
                result_data = {
                    'sql': '',
                    'thought': thought or err,
                    'intent': 'chat',
                    'edit_mode': None,
                    'replacements': [],
                }
                yield TextToSqlStreamEvent(
                    event_type='result',
                    content=result_data['thought'],
                    is_finished=True,
                    data=result_data,
                )
                return NodeResult(
                    success=True,
                    output=result_data,
                    output_variables={
                        f'{output_variable}_sql': '',
                        f'{output_variable}_thought': result_data['thought'],
                    },
                    tokens_used=total_tokens,
                    elapsed_time=int((time.time() - start_time) * 1000),
                    metadata={
                        'thought': result_data['thought'],
                        'intent': 'chat',
                        'suggested_next_node': 'db_sql',
                    },
                )
            
            # Step 4: 格式化 SQL
            sql = self._format_sql(sql)
            
            elapsed_time = int((time.time() - start_time) * 1000)
            
            # 构建输出
            result_data = {
                'sql': sql,
                'thought': thought,
                'intent': intent,
                'edit_mode': edit_mode,
                'replacements': replacements,
            }
            
            yield TextToSqlStreamEvent(
                event_type='result',
                content='SQL 生成完成',
                is_finished=True,
                data=result_data,
            )
            
            return NodeResult(
                success=True,
                output=result_data,
                output_variables={
                    f'{output_variable}_sql': sql,
                    f'{output_variable}_thought': thought,
                },
                tokens_used=total_tokens,
                elapsed_time=elapsed_time,
                metadata={
                    'thought': thought,
                    'intent': intent,
                    'edit_mode': edit_mode,
                    'suggested_next_node': 'db_sql',
                },
            )
            
        except Exception as e:
            logger.exception(f'Text-to-SQL 流式执行失败: {e}')
            yield TextToSqlStreamEvent(
                event_type='error',
                content=str(e),
                is_finished=True,
            )
            return NodeResult(
                success=False,
                error=str(e),
                elapsed_time=int((time.time() - start_time) * 1000),
            )
    
    async def _get_schema_context(
        self, 
        db_connection: str, 
        schema_name: str = 'public',
        selected_tables: List[str] = None,
        include_relations: bool = True,
        manual_relations: List[Dict[str, Any]] = None
    ) -> str:
        """获取数据库 Schema 上下文"""
        try:
            from core.database_manager.service import AsyncDatabaseManagerService
            
            # 创建数据库服务实例
            db_service = await AsyncDatabaseManagerService.create(db_connection)
            schema_name = self._resolve_schema_name(db_service, schema_name)
            
            # 获取表列表
            if selected_tables and len(selected_tables) > 0:
                tables = selected_tables
            else:
                # 获取所有表
                tables_info = await db_service.get_tables(schema_name=schema_name)
                tables = [
                    t.get('table_name') or t.get('name')
                    for t in tables_info[:20]
                    if t.get('table_name') or t.get('name')
                ]  # 限制最多 20 个表
            
            schema_parts = []
            table_relations = []
            
            for table_name in tables:
                try:
                    columns = await db_service.get_table_columns(table_name, schema_name)
                    
                    col_desc = []
                    for col in columns:
                        col_name = col.get('column_name') or col.get('name', '')
                        col_type = col.get('data_type') or col.get('type', '')
                        col_str = f"  - {col_name} ({col_type})"
                        if col.get('description') or col.get('comment'):
                            col_str += f" -- {col.get('description') or col.get('comment')}"
                        if col.get('is_primary_key'):
                            col_str += " [PK]"
                        if col.get('is_foreign_key'):
                            col_str += " [FK]"
                        col_desc.append(col_str)
                    
                    full_table_name = self._format_schema_table_name(
                        db_service, schema_name, table_name
                    )
                    table_schema = f"表: {full_table_name}\n" + "\n".join(col_desc)
                    schema_parts.append(table_schema)
                    
                    # 获取外键关系（从数据库）
                    if include_relations:
                        try:
                            constraints = await db_service.get_table_constraints(table_name, schema_name)
                            for constraint in constraints:
                                constraint_type = (
                                    constraint.get('constraint_type')
                                    or constraint.get('type', '')
                                )
                                if constraint_type != 'FOREIGN KEY':
                                    continue
                                source_full_name = self._format_schema_table_name(
                                    db_service, schema_name, table_name
                                )
                                foreign_table = (
                                    constraint.get('referenced_table')
                                    or constraint.get('foreign_table')
                                    or ''
                                )
                                target_full_name = self._format_schema_table_name(
                                    db_service, schema_name, foreign_table
                                )
                                source_columns = (
                                    constraint.get('columns')
                                    or constraint.get('column')
                                    or ''
                                )
                                foreign_columns = (
                                    constraint.get('referenced_columns')
                                    or constraint.get('foreign_column')
                                    or ''
                                )
                                relation = (
                                    f"  {source_full_name}.{source_columns} → "
                                    f"{target_full_name}.{foreign_columns}"
                                )
                                table_relations.append(relation)
                        except Exception as e:
                            logger.debug(f'获取表 {table_name} 外键关系失败: {e}')
                    
                except Exception as e:
                    logger.warning(f'获取表 {table_name} 结构失败: {e}')
            
            # 添加手动指定的表关系（逻辑外键）
            if manual_relations:
                for rel in manual_relations:
                    source_table = rel.get('sourceTable', '')
                    source_field = rel.get('sourceField', '')
                    target_table = rel.get('targetTable', '')
                    target_field = rel.get('targetField', '')
                    if source_table and source_field and target_table and target_field:
                        relation = f"  {source_table}.{source_field} → {target_table}.{target_field} (逻辑外键)"
                        table_relations.append(relation)
            
            # 组装最终的 Schema 上下文
            result = "\n\n".join(schema_parts)
            
            if table_relations:
                result += "\n\n## 表关系（外键）\n" + "\n".join(table_relations)
            
            return result
            
        except Exception as e:
            logger.exception(f'获取 Schema 上下文失败: {e}')
            return ''
    
    @staticmethod
    def _resolve_schema_name(db_service, schema_name: str) -> str:
        """按连接类型解析有效 schema，避免非 PG 库误用 public。"""
        if db_service._uses_schema_layer():
            if not schema_name or (
                schema_name == 'public' and db_service.db_type != 'postgresql'
            ):
                return db_service._default_schema()
            return schema_name
        return schema_name or ''

    @staticmethod
    def _format_schema_table_name(db_service, schema_name: str, table_name: str) -> str:
        if not table_name:
            return table_name
        if db_service._uses_schema_layer() and schema_name:
            return f"{schema_name}.{table_name}"
        return table_name
    
    async def _get_db_type(self, db_connection: str) -> str:
        """获取数据库类型"""
        try:
            from core.database_manager.service import AsyncDatabaseManagerService
            db_service = await AsyncDatabaseManagerService.create(db_connection)
            return db_service.db_type.upper()
        except Exception:
            return 'PostgreSQL'
    
    def _call_llm_with_function_calling(
        self,
        llm_service,
        model_id: str,
        db_type: str,
        schema_context: str,
        user_question: str,
        sql_type: str = 'query',
        current_sql: str = '',
    ) -> Generator[TextToSqlStreamEvent, None, Tuple[Dict[str, Any], int]]:
        """
        使用 Function Calling 调用 LLM 生成 SQL
        
        Args:
            llm_service: LLM 服务实例
            model_id: 模型 ID
            db_type: 数据库类型
            schema_context: Schema 上下文
            user_question: 用户问题
            
        Yields:
            TextToSqlStreamEvent: 流式输出事件
            
        Returns:
            tuple: (llm_result, total_tokens)
        """
        conversation_history = []
        if isinstance(self.config, dict):
            conversation_history = self.config.get('conversation_history') or []

        messages = self._build_chat_messages(
            db_type=db_type,
            schema_context=schema_context,
            user_question=user_question,
            conversation_history=conversation_history,
            current_sql=current_sql,
            use_function_calling=True,
            sql_type=sql_type,
        )
        
        # 定义工具
        tools = [build_text_to_sql_tool(sql_type)]
        
        # 累积工具调用参数
        accumulated_arguments = ''
        total_tokens = 0
        tool_call_received = False
        
        for chunk in llm_service.chat_stream_sync(
            model_id=model_id,
            messages=messages,
            temperature=0.1,
            max_tokens=2048,
            tools=tools,
            tool_choice='required',  # 强制使用工具
        ):
            # 处理工具调用增量
            if chunk.tool_call_delta:
                delta_args = chunk.tool_call_delta.get('arguments', '')
                if delta_args:
                    accumulated_arguments += delta_args
                    # 流式输出工具调用参数
                    yield TextToSqlStreamEvent(
                        event_type='sql_chunk',
                        content=delta_args,
                        is_finished=False,
                    )
            
            # 处理完整的工具调用
            if chunk.tool_calls:
                tool_call_received = True
                for tool_call in chunk.tool_calls:
                    if tool_call.name == 'generate_sql':
                        # 解析工具调用参数
                        arguments = tool_call.arguments
                        if isinstance(arguments, str):
                            arguments = json.loads(arguments)
                        
                        yield TextToSqlStreamEvent(
                            event_type='sql_chunk',
                            content='',
                            is_finished=True,
                        )
                        
                        return (arguments, total_tokens)
            
            # 记录 token 使用
            if chunk.is_finished and chunk.total_tokens > 0:
                total_tokens = chunk.total_tokens
        
        # 如果没有收到工具调用，尝试从累积的参数中解析
        if accumulated_arguments and not tool_call_received:
            try:
                arguments = json.loads(accumulated_arguments)
                yield TextToSqlStreamEvent(
                    event_type='sql_chunk',
                    content='',
                    is_finished=True,
                )
                return (arguments, total_tokens)
            except json.JSONDecodeError:
                pass
        
        # Function Calling 失败
        raise ValueError('Function Calling 未返回有效的工具调用')
    
    def _parse_llm_response(self, content: str) -> Optional[Dict[str, Any]]:
        """解析 LLM 响应（Fallback 方式）"""
        try:
            # 尝试直接解析 JSON
            return json.loads(content)
        except json.JSONDecodeError:
            pass
        
        # 尝试从 markdown 代码块中提取 JSON
        import re
        json_match = re.search(r'```(?:json)?\s*([\s\S]*?)\s*```', content)
        if json_match:
            try:
                return json.loads(json_match.group(1))
            except json.JSONDecodeError:
                pass
        
        # 尝试提取 {...} 部分
        brace_match = re.search(r'\{[\s\S]*\}', content)
        if brace_match:
            try:
                return json.loads(brace_match.group(0))
            except json.JSONDecodeError:
                pass
        
        logger.warning(f'无法解析 LLM 响应: {content[:500]}')
        return None
    
    def _validate_sql(self, sql: str, sql_type: str = 'query') -> bool:
        """验证 SQL 安全性"""
        return validate_generated_sql(sql, resolve_sql_type(sql_type))
    
    def _format_sql(self, sql: str) -> str:
        """
        格式化 SQL 语句
        
        Args:
            sql: 原始 SQL 语句
            
        Returns:
            格式化后的 SQL 语句
        """
        try:
            # 去除可能的 Markdown 代码块标记
            sql_cleaned = sql.strip()
            if sql_cleaned.startswith('```'):
                lines = sql_cleaned.split('\n')
                if lines:
                    lines = lines[1:]
                if lines and lines[-1].strip() == '```':
                    lines = lines[:-1]
                sql_cleaned = '\n'.join(lines).strip()
            
            # 使用 sqlparse 格式化
            formatted_sql = sqlparse.format(
                sql_cleaned,
                reindent=True,              # 重新缩进
                keyword_case='upper',       # 关键字大写
                identifier_case='lower',    # 标识符小写
                strip_comments=False,       # 保留注释
                use_space_around_operators=True,  # 操作符周围加空格
            )
            
            return formatted_sql.strip()
        except Exception as e:
            logger.warning(f"SQL 格式化失败: {e}, 返回原始 SQL")
            return sql
