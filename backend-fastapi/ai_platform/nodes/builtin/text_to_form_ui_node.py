"""
Text-to-FormUI 节点

根据自然语言对话修改/生成表单设计器 items 配置
"""
import copy
import json
import logging
import re
import time
import uuid
from typing import Any, Dict, List, Optional, Tuple, AsyncGenerator

from ai_platform.nodes.builtin.form_ui_design_node import FormUIDesignNode

from ..base import BaseNode, NodeContext, NodeResult
from ..registry import NodeRegistry

logger = logging.getLogger(__name__)

LAYOUT_COMPONENT_TYPES = frozenset({
    'grid', 'grid-layout', 'divider', 'collapse', 'zq-collapse', 'tabs', 'zq-tabs',
    'title', 'spacer', 'steps', 'button', 'button-dropdown', 'alert',
})

FORM_ITEM_TYPES = [
    'input', 'textarea', 'rich-text', 'select', 'cascader', 'tree-select',
    'radio', 'checkbox', 'transfer', 'date', 'input-number', 'time',
    'switch', 'slider', 'rate', 'color', 'dept-selector', 'user-selector',
    'role-selector', 'post-selector', 'image-selector', 'file-selector',
    'sub-table', 'code-generator', 'formula-input', 'table-selector',
    'form-selector', 'signature-pad', 'grid', 'tabs', 'zq-tabs', 'collapse',
    'zq-collapse', 'steps', 'title', 'divider', 'spacer', 'button', 'alert',
]

SELECT_OPTION_TYPES = frozenset({
    'select', 'radio', 'checkbox', 'cascader', 'tree-select', 'transfer',
})

FORM_UI_CONFIG_GUIDE = """
## 栅格布局 grid（极其重要）
设计器基于 Element Plus 24 栅格，**顶层扁平字段上的 colSpan 不会生效**，必须输出 `type=grid` 容器。

### 正确结构（设计器最终格式）
- 每一「行」是一个 `type: "grid"` 容器
- 行内各列使用 `columns: [{ span, children: [字段组件] }, ...]`
- span 之和通常为 24：单列 24、双列 12+12、三列 8+8+8、四列 6+6+6+6
- 业务字段放在 `columns[i].children` 中，不要放在 grid 顶层 children

### 三列示例（每行 3 个组件）
```json
{
  "type": "grid",
  "label": "",
  "props": { "gutter": 16, "justify": "start", "align": "top" },
  "columns": [
    { "span": 8, "children": [{ "type": "input", "field": "a", "label": "字段A" }] },
    { "span": 8, "children": [{ "type": "input", "field": "b", "label": "字段B" }] },
    { "span": 8, "children": [{ "type": "input", "field": "c", "label": "字段C" }] }
  ]
}
```

### 布局规则
- 用户要求「每行 N 个」：span = 24 // N（N=2→12，N=3→8，N=4→6）
- textarea / rich-text / sub-table / divider / title 必须单独占满一行：`columns: [{ "span": 24, "children": [...] }]`
- 修改已有表单时，应重组为 grid 结构，不要仅在扁平字段上设置 colSpan
- 也可使用中间格式 `grid-layout`（children 带 colSpan），服务端会转换；但优先直接输出 `grid` + `columns`

## 校验与正则（重要）
- 自定义正则校验必须使用 **regList**，不要写在 rules.pattern 或 props 里
- regList 格式：`[{"pattern": "^正则表达式$", "message": "错误提示"}]`
- pattern 为 JavaScript 正则字符串，反斜杠需 JSON 转义（如手机号 `"^1[3-9]\\\\d{9}$"`）
- 内置类型校验可用 rules：`[{"type": "email", "message": "邮箱格式不正确", "trigger": "blur"}]`
- 必填字段：`props.required: true`，或 `rules: [{"required": true, "message": "xxx不能为空", "trigger": "blur"}]`

## 选择类组件静态选项（重要）
- 用户要求「静态选项 / 固定选项 / 下拉选项 / 枚举」时，必须配置 **options** 数组
- **静态选项不要设置 dataSource**（无 dataSource 即表示静态数据）
- options 格式：`[{"label": "显示文本", "value": "存储值"}]`，label 用中文，value 用字符串或数字
- 适用组件：select、radio、checkbox（cascader/tree-select 可在 options 项中加 children）
- select 静态选项示例：
```json
{
  "type": "select",
  "field": "status",
  "label": "状态",
  "props": { "placeholder": "请选择状态", "clearable": true, "filterable": true },
  "options": [
    { "label": "启用", "value": "1" },
    { "label": "禁用", "value": "0" }
  ]
}
```
- radio / checkbox 同样使用 options；用户给出选项列表时必须完整写入 options
- 仅当用户明确要求字典、接口、表单数据源时才设置 dataSource（type 为 dict/api/formData/dataSource）

## 布局组件 zq-tabs（重要）
- **zq-tabs** 是胶囊式标签页布局容器，与 Element Plus 的 **tabs** 不同
- 用户提到「ZQ标签页 / zq-tabs / 胶囊标签 / 侧边标签导航」时，**必须**使用 type=zq-tabs，不要用 tabs
- 各页签内的业务字段必须放在 **items[].children** 中，**禁止**放在 zq-tabs 容器顶层的 children
- zq-tabs 结构示例：
```json
{
  "type": "zq-tabs",
  "label": "",
  "props": {
    "vertical": false,
    "width": "fit-content",
    "itemWidth": "120px"
  },
  "items": [
    {
      "label": "基本信息",
      "name": "basic",
      "icon": "lucide:user",
      "children": [
        { "type": "input", "field": "name", "label": "姓名", "props": { "placeholder": "请输入姓名" } }
      ]
    },
    {
      "label": "订单明细",
      "name": "detail",
      "icon": "",
      "children": [
        { "type": "sub-table", "field": "order_detail", "label": "明细", "children": [] }
      ]
    }
  ]
}
```
- items[] 每项必填：**label**（页签标题）、**name**（唯一标识，字符串）、**children**（该页签内组件数组，可为空数组）
- icon 可选，Lucide 图标字符串，格式 `lucide:图标名`（如 lucide:user、lucide:file-text），无图标时用 ""
- props 说明：vertical=true 垂直标签（左侧导航）；width 标签栏宽度（如 "240px"、"fit-content"）；itemWidth 单个标签固定宽度（如 "120px"）
- zq-tabs **不要**使用 tabPosition、type(card/border-card) 等 Element tabs 专用 props
- 仅当用户明确要求 Element 标签页 / 卡片标签时，才使用 type=tabs（items 无 icon，props 可用 tabPosition）

## 布局组件 zq-collapse（重要）
- **zq-collapse** 是 ZQ 单面板折叠容器，与 Element Plus 的多面板 **collapse** 不同
- 用户提到「ZQ折叠面板 / zq-collapse / ZQ折叠」时，**必须**使用 type=zq-collapse，不要用 collapse
- 业务字段必须放在顶层 **children** 中（单面板，无需 items / fd-collapse-item）
- props：title、defaultExpanded、variant(border|background|plain)、arrowPosition(left|right)
- zq-collapse 结构示例：
```json
{
  "type": "zq-collapse",
  "label": "",
  "props": {
    "title": "基本信息",
    "defaultExpanded": true,
    "variant": "border",
    "arrowPosition": "left"
  },
  "children": [
    { "type": "input", "field": "name", "label": "姓名", "props": { "placeholder": "请输入姓名" } }
  ]
}
```
- **禁止**给 zq-collapse 使用 accordion，也**不要**输出 items[] 多面板结构（那是 collapse）
"""

TEXT_TO_FORM_UI_TOOL = {
    'name': 'generate_form_ui',
    'description': '根据用户需求生成或修改表单 UI 配置（完整 items 列表）',
    'parameters': {
        'type': 'object',
        'properties': {
            'thought': {
                'type': 'string',
                'description': '分析思路，简要说明如何理解需求并调整表单布局',
            },
            'layout': {
                'type': 'object',
                'description': '表单全局布局',
                'properties': {
                    'labelWidth': {'type': 'integer'},
                    'labelPosition': {
                        'type': 'string',
                        'enum': ['left', 'right', 'top'],
                    },
                    'size': {
                        'type': 'string',
                        'enum': ['default', 'large', 'small'],
                    },
                },
            },
            'items': {
                'type': 'array',
                'description': '完整的表单组件树（FormItemSchema 列表）',
                'items': {'$ref': '#/$defs/form_item'},
            },
        },
        'required': ['thought', 'items'],
        '$defs': {
            'form_item': {
                'type': 'object',
                'properties': {
                    'type': {'type': 'string'},
                    'field': {'type': 'string'},
                    'label': {'type': 'string'},
                    'props': {'type': 'object'},
                    'rules': {
                        'type': 'array',
                        'description': 'Element Plus 校验规则（required/type/max 等）',
                    },
                    'regList': {
                        'type': 'array',
                        'description': '自定义正则校验列表',
                        'items': {
                            'type': 'object',
                            'properties': {
                                'pattern': {'type': 'string'},
                                'message': {'type': 'string'},
                            },
                            'required': ['pattern', 'message'],
                        },
                    },
                    'options': {
                        'type': 'array',
                        'description': '静态选项（select/radio/checkbox 等）',
                        'items': {
                            'type': 'object',
                            'properties': {
                                'label': {'type': 'string'},
                                'value': {},
                                'children': {
                                    'type': 'array',
                                    'items': {'type': 'object'},
                                },
                            },
                            'required': ['label', 'value'],
                        },
                    },
                    'dataSource': {
                        'type': 'object',
                        'description': '非静态数据源（dict/api/formData），静态选项时不要设置',
                    },
                    'colSpan': {'type': 'integer'},
                    'children': {
                        'type': 'array',
                        'items': {'$ref': '#/$defs/form_item'},
                    },
                    'columns': {
                        'type': 'array',
                        'items': {
                            'type': 'object',
                            'properties': {
                                'span': {'type': 'integer'},
                                'children': {
                                    'type': 'array',
                                    'items': {'$ref': '#/$defs/form_item'},
                                },
                            },
                        },
                    },
                    'items': {
                        'type': 'array',
                        'description': 'zq-tabs/tabs/collapse/steps 页签或面板列表',
                        'items': {
                            'type': 'object',
                            'properties': {
                                'label': {
                                    'type': 'string',
                                    'description': 'zq-tabs/tabs 页签标题',
                                },
                                'title': {
                                    'type': 'string',
                                    'description': 'collapse 面板标题',
                                },
                                'name': {
                                    'type': 'string',
                                    'description': '页签/面板唯一标识（zq-tabs 必填）',
                                },
                                'icon': {
                                    'type': 'string',
                                    'description': 'zq-tabs 页签图标，如 lucide:user',
                                },
                                'description': {'type': 'string'},
                                'children': {
                                    'type': 'array',
                                    'description': '页签/面板内的表单组件',
                                    'items': {'$ref': '#/$defs/form_item'},
                                },
                            },
                        },
                    },
                },
                'required': ['type', 'label'],
            },
        },
    },
}

TEXT_TO_FORM_UI_SYSTEM_PROMPT_FC = """你是一个专业的低代码表单 UI 设计助手。

## 设计规范
1. 输出完整的 items 列表（不要只输出 diff），用户会整体替换预览
2. field 必须来自下方「可用字段」，布局容器（grid/zq-tabs/zq-collapse/tabs/collapse 等）可不设 field
3. 不要绑定系统字段：id、sys_*、is_deleted、sort，以及从表外键字段
4. 主表业务字段放主区域；从表使用 type=sub-table，field=从表 tableName，children 为从表字段组件
   - **每个从表在整个 items 树中只能出现一次**（相同 field 不要重复添加）
   - 修改已有表单时保留已有 sub-table 的位置与 children，除非用户明确要求调整子表
5. 布局必须使用 type=grid + columns（见栅格布局说明）：默认双列 span=12；用户要求每行 3 个则 span=8；全宽组件单独一行 span=24
6. 用户要求分 Tab / 标签页 / 分组展示时：优先使用 **zq-tabs**（见上方 zq-tabs 说明），字段放入 items[].children；要求折叠分组时使用 **zq-collapse**，字段放入 children
7. 组件 type 只能从支持列表中选择：{component_types}
8. 布局容器（grid/zq-tabs/zq-collapse/tabs/collapse 等）label 可为空字符串；业务字段组件必须有 label
9. 必填字段在 props 中设置 required: true；保持合理的 placeholder（props.placeholder）

{config_guide}

## 可用字段
{fields_context}

## 输出要求
使用 generate_form_ui 函数返回 thought、layout（可选）、items。
"""

TEXT_TO_FORM_UI_REVISION_CONTEXT = """

## 当前表单 UI
用户可能基于已有设计继续修改。请输出**完整**新 items（不要只输出变更部分）：
```json
{current_form_ui}
```
"""

TEXT_TO_FORM_UI_SYSTEM_PROMPT = """你是一个专业的低代码表单 UI 设计助手。根据用户需求输出 JSON。

## 输出格式（极其重要）
- 严格只输出一个 JSON 对象，禁止输出解释性文字、Markdown 或代码块
- 修改已有表单时，items 必须是**完整**列表（不要只输出 diff）
- JSON 结构如下：
{{
  "thought": "分析思路",
  "layout": {{ "labelWidth": 100, "labelPosition": "top", "size": "default" }},
  "items": []
}}

## 可用字段
{fields_context}

## 组件 type
{component_types}

{config_guide}
"""


FORM_UI_JSON_REPAIR_PROMPT = (
    '上一次回复不是合法 JSON。请根据当前对话与已有表单 UI，'
    '严格只输出 JSON 对象（含 thought、layout、items），'
    'items 必须是完整列表，不要输出任何额外说明。'
)


@NodeRegistry.register
class TextToFormUINode(BaseNode):
    """自然语言对话生成/修改表单 UI"""

    node_type = 'text_to_form_ui'
    node_name = 'Text-to-FormUI'
    node_category = 'form'
    node_icon = 'layout-template'
    node_description = '根据对话生成或修改表单 UI 配置'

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
            user_description = str(self.config.get('user_description', '') or '').strip()
            model_id = self.config.get('model_id', '')
            table_configs = self.config.get('table_configs') or []
            conversation_history = self.config.get('conversation_history') or []
            current_form_ui = self.config.get('current_form_ui')

            if isinstance(table_configs, str):
                try:
                    table_configs = json.loads(table_configs)
                except json.JSONDecodeError:
                    table_configs = []

            if isinstance(conversation_history, str):
                try:
                    conversation_history = json.loads(conversation_history)
                except json.JSONDecodeError:
                    conversation_history = []

            if isinstance(current_form_ui, str) and current_form_ui.strip():
                try:
                    current_form_ui = json.loads(current_form_ui)
                except json.JSONDecodeError:
                    current_form_ui = None

            if not user_description:
                return NodeResult(success=False, error='请输入表单设计需求描述')
            if not model_id:
                return NodeResult(success=False, error='请选择 LLM 模型')
            if not table_configs:
                return NodeResult(success=False, error='表配置不能为空')

            from ai_platform.services.llm_service import LLMService
            from ai_platform.utils.llm_attachment_utils import (
                resolve_model_capabilities,
                should_use_function_calling,
            )

            llm_service = LLMService(context.db_session)
            model_caps = await resolve_model_capabilities(context.db_session, model_id)
            use_function_calling = should_use_function_calling(model_caps)
            if not use_function_calling:
                logger.info(
                    'TextToFormUINode - 使用 JSON 模式: provider=%s model=%s display=%s',
                    model_caps.get('provider_type'),
                    model_caps.get('model_name'),
                    model_caps.get('display_name'),
                )

            fields_context = self._build_fields_context(table_configs)
            component_types_str = ', '.join(FORM_ITEM_TYPES)
            llm_result = None
            raw_response = ''

            if use_function_calling:
                try:
                    messages = self._build_chat_messages(
                        user_description=user_description,
                        conversation_history=conversation_history,
                        current_form_ui=current_form_ui,
                        fields_context=fields_context,
                        component_types_str=component_types_str,
                        use_function_calling=True,
                    )
                    response = await llm_service.chat_async(
                        model_id=model_id,
                        messages=messages,
                        temperature=0.2,
                        max_tokens=8192,
                        tools=[TEXT_TO_FORM_UI_TOOL],
                        tool_choice='required',
                    )
                    if response.tool_calls:
                        tool_call = response.tool_calls[0]
                        if tool_call.name == 'generate_form_ui':
                            arguments = tool_call.arguments
                            if isinstance(arguments, str):
                                llm_result = json.loads(arguments)
                            else:
                                llm_result = arguments
                except Exception as fc_error:
                    logger.warning('TextToFormUINode - Function Calling 失败: %s', fc_error)

            if not llm_result:
                messages = self._build_chat_messages(
                    user_description=user_description,
                    conversation_history=conversation_history,
                    current_form_ui=current_form_ui,
                    fields_context=fields_context,
                    component_types_str=component_types_str,
                    use_function_calling=False,
                )
                llm_result, raw_response, _ = await self._chat_for_json_result(
                    llm_service=llm_service,
                    model_id=model_id,
                    messages=messages,
                )
                if not llm_result:
                    llm_result = self._try_local_revision_fallback(
                        user_description=user_description,
                        llm_text=raw_response,
                        current_form_ui=current_form_ui,
                    )
                if not llm_result:
                    return NodeResult(
                        success=False,
                        error='LLM 响应解析失败，请重试',
                        metadata={'raw_response': raw_response},
                    )

            normalized = self._normalize_result(llm_result, table_configs)
            if not normalized.get('success'):
                return NodeResult(success=False, error=normalized.get('error', '结构校验失败'))

            elapsed_time = int((time.time() - start_time) * 1000)
            result_data = normalized['data']
            return NodeResult(
                success=True,
                output=result_data,
                output_variables={
                    'form_ui_result': result_data,
                    'thought': result_data.get('thought', ''),
                },
                metadata={'elapsed_ms': elapsed_time},
            )
        except Exception as exc:
            logger.exception('TextToFormUINode 执行失败: %s', exc)
            return NodeResult(success=False, error=f'节点执行失败: {str(exc)}')

    async def stream_events_async(
        self,
        context: NodeContext,
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """流式执行，产出 thought / complete / error 事件。"""
        try:
            parsed = self._parse_runtime_config(context)
            if parsed.get('error'):
                yield {'type': 'error', 'message': parsed['error']}
                return

            user_description = parsed['user_description']
            model_id = parsed['model_id']
            table_configs = parsed['table_configs']
            conversation_history = parsed['conversation_history']
            current_form_ui = parsed['current_form_ui']
            enable_thinking = bool(parsed.get('enable_thinking', True))

            from ai_platform.services.llm_service import LLMService
            from ai_platform.utils.llm_attachment_utils import (
                build_thinking_request_kwargs,
                resolve_model_capabilities,
            )

            llm_service = LLMService(context.db_session)
            model_caps = await resolve_model_capabilities(context.db_session, model_id)
            thinking_kwargs = build_thinking_request_kwargs(
                model_caps.get('provider_type', ''),
                enable_thinking=enable_thinking,
            )

            from ai_platform.utils.form_ai_intent_utils import (
                INTENT_CHAT,
                SCENARIO_FORM_UI,
                classify_form_ai_intent,
                stream_form_ai_chat_reply,
            )

            has_current_design = bool((current_form_ui or {}).get('items'))
            intent = await classify_form_ai_intent(
                llm_service=llm_service,
                model_id=model_id,
                user_message=user_description,
                scenario=SCENARIO_FORM_UI,
                conversation_history=conversation_history,
                has_attachments=False,
                has_current_design=has_current_design,
                provider_type=model_caps.get('provider_type', ''),
                enable_thinking=False,
            )
            if intent == INTENT_CHAT:
                async for event in stream_form_ai_chat_reply(
                    llm_service=llm_service,
                    model_id=model_id,
                    user_message=user_description,
                    scenario=SCENARIO_FORM_UI,
                    conversation_history=conversation_history,
                    provider_type=model_caps.get('provider_type', ''),
                    enable_thinking=enable_thinking,
                ):
                    yield event
                return

            fields_context = self._build_fields_context(table_configs)
            component_types_str = ', '.join(FORM_ITEM_TYPES)
            messages = self._build_chat_messages(
                user_description=user_description,
                conversation_history=conversation_history,
                current_form_ui=current_form_ui,
                fields_context=fields_context,
                component_types_str=component_types_str,
                use_function_calling=False,
            )

            reasoning_content = ''
            content_buffer = ''
            async for chunk in llm_service.chat_stream(
                model_id=model_id,
                messages=messages,
                temperature=0.2,
                max_tokens=8192,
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
                    model_id=model_id,
                    messages=messages,
                    thinking_kwargs=thinking_kwargs,
                )
                if enable_thinking and not reasoning_content and repair_reasoning:
                    reasoning_content = repair_reasoning
                    yield {'type': 'thought', 'content': reasoning_content}
            if not llm_result:
                llm_result = self._try_local_revision_fallback(
                    user_description=user_description,
                    llm_text=raw_response,
                    current_form_ui=current_form_ui,
                )
            if not llm_result:
                yield {
                    'type': 'error',
                    'message': 'LLM 响应解析失败，请重试',
                    'raw_response': raw_response,
                }
                return

            normalized = self._normalize_result(llm_result, table_configs)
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
            logger.exception('TextToFormUINode 流式执行失败: %s', exc)
            yield {'type': 'error', 'message': f'节点执行失败: {str(exc)}'}

    def _parse_runtime_config(self, context: NodeContext) -> Dict[str, Any]:
        user_description = str(self.config.get('user_description', '') or '').strip()
        model_id = self.config.get('model_id', '')
        table_configs = self.config.get('table_configs') or []
        conversation_history = self.config.get('conversation_history') or []
        current_form_ui = self.config.get('current_form_ui')

        if isinstance(table_configs, str):
            try:
                table_configs = json.loads(table_configs)
            except json.JSONDecodeError:
                table_configs = []

        if isinstance(conversation_history, str):
            try:
                conversation_history = json.loads(conversation_history)
            except json.JSONDecodeError:
                conversation_history = []

        if isinstance(current_form_ui, str) and current_form_ui.strip():
            try:
                current_form_ui = json.loads(current_form_ui)
            except json.JSONDecodeError:
                current_form_ui = None

        if not user_description:
            return {'error': '请输入表单设计需求描述'}
        if not model_id:
            return {'error': '请选择 LLM 模型'}
        if not table_configs:
            return {'error': '表配置不能为空'}

        return {
            'user_description': user_description,
            'model_id': model_id,
            'table_configs': table_configs,
            'conversation_history': conversation_history,
            'current_form_ui': current_form_ui,
            'enable_thinking': bool(self.config.get('enable_thinking', True)),
        }

    def _build_fields_context(self, table_configs: List[Dict[str, Any]]) -> str:
        ui_node = FormUIDesignNode()
        lines: List[str] = []
        for table in table_configs:
            if not isinstance(table, dict):
                continue
            table_name = table.get('tableName', '')
            alias = table.get('alias', table_name)
            table_type = table.get('type', 'main')
            lines.append(f'### {alias} ({table_name}) [{table_type}]')
            foreign_key = table.get('foreignKey', '')
            for field in table.get('fields') or []:
                if not isinstance(field, dict):
                    continue
                name = field.get('name', '')
                if not name or name in ui_node.SYSTEM_FIELDS:
                    continue
                if foreign_key and name == foreign_key:
                    continue
                comment = field.get('comment', name)
                field_type = field.get('type', 'varchar')
                nullable = field.get('nullable', True)
                lines.append(
                    f'- {name}: {comment} ({field_type}, '
                    f'{"可空" if nullable else "必填"})',
                )
        return '\n'.join(lines) if lines else '（无可用业务字段）'

    def _build_chat_messages(
        self,
        *,
        user_description: str,
        conversation_history: List[Any],
        current_form_ui: Optional[Dict[str, Any]],
        fields_context: str,
        component_types_str: str,
        use_function_calling: bool,
    ) -> List[Dict[str, Any]]:
        prompt_template = (
            TEXT_TO_FORM_UI_SYSTEM_PROMPT_FC
            if use_function_calling
            else TEXT_TO_FORM_UI_SYSTEM_PROMPT
        )
        system_prompt = prompt_template.format(
            fields_context=fields_context,
            component_types=component_types_str,
            config_guide=FORM_UI_CONFIG_GUIDE,
        )
        if current_form_ui and current_form_ui.get('items'):
            snapshot = {
                'layout': current_form_ui.get('layout', {}),
                'items': current_form_ui.get('items', []),
            }
            system_prompt += TEXT_TO_FORM_UI_REVISION_CONTEXT.format(
                current_form_ui=json.dumps(snapshot, ensure_ascii=False, indent=2),
            )

        messages: List[Dict[str, Any]] = [{'role': 'system', 'content': system_prompt}]
        for item in conversation_history:
            if not isinstance(item, dict):
                continue
            role = str(item.get('role', '')).strip()
            content = str(item.get('content', '')).strip()
            if role in ('user', 'assistant') and content:
                messages.append({'role': role, 'content': content})
        messages.append({'role': 'user', 'content': user_description})
        return messages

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
            temperature=0.2,
            max_tokens=8192,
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
            {'role': 'user', 'content': FORM_UI_JSON_REPAIR_PROMPT},
        ]
        repair_response = await llm_service.chat_async(
            model_id=model_id,
            messages=repair_messages,
            temperature=0.1,
            max_tokens=8192,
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

    def _try_local_revision_fallback(
        self,
        *,
        user_description: str,
        llm_text: str,
        current_form_ui: Optional[Dict[str, Any]],
    ) -> Optional[Dict[str, Any]]:
        if not current_form_ui or not current_form_ui.get('items'):
            return None

        combined = f'{user_description} {llm_text}'.lower()
        items = copy.deepcopy(current_form_ui.get('items') or [])
        layout = copy.deepcopy(current_form_ui.get('layout') or {})
        thought = (llm_text or user_description).strip()
        modified = False

        hide_label_keywords = ('隐藏', '置空', 'hide', 'empty', '去掉标题', '不显示标题')
        label_target_keywords = ('标题', 'label', '子表', 'sub-table', 'sub table', 'subtable')
        if any(keyword in combined for keyword in hide_label_keywords) and any(
            keyword in combined for keyword in label_target_keywords
        ):
            modified = self._clear_sub_table_labels(items) or modified

        if not modified:
            return None

        logger.info('TextToFormUINode - 使用本地规则回退应用表单修改')
        return {
            'thought': thought,
            'layout': layout,
            'items': items,
        }

    def _clear_sub_table_labels(self, items: List[Dict[str, Any]]) -> bool:
        modified = False
        for item in items:
            if not isinstance(item, dict):
                continue
            if item.get('type') == 'sub-table' and item.get('label'):
                item['label'] = ''
                modified = True
            for child_key in ('children',):
                child_items = item.get(child_key) or []
                if isinstance(child_items, list):
                    modified = self._clear_sub_table_labels(child_items) or modified
            for col in item.get('columns') or []:
                if isinstance(col, dict):
                    modified = self._clear_sub_table_labels(col.get('children') or []) or modified
            for tab in item.get('items') or []:
                if isinstance(tab, dict):
                    modified = self._clear_sub_table_labels(tab.get('children') or []) or modified
        return modified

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

        logger.warning('TextToFormUINode - 无法解析 LLM 响应: %s', content[:500])
        return None

    def _normalize_result(
        self,
        llm_result: Dict[str, Any],
        table_configs: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        thought = llm_result.get('thought', '')
        items = llm_result.get('items')
        if not isinstance(items, list):
            return {'success': False, 'error': 'items 必须是数组'}

        self._ensure_item_ids(items)
        self._normalize_form_items(items)
        layout = llm_result.get('layout') or {}
        if not isinstance(layout, dict):
            layout = {}

        return {
            'success': True,
            'data': {
                'thought': thought,
                'layout': layout,
                'items': items,
                'table_configs': table_configs,
            },
        }

    def _ensure_item_ids(self, items: List[Dict[str, Any]]) -> None:
        for item in items:
            if not isinstance(item, dict):
                continue
            if not item.get('id'):
                item['id'] = str(uuid.uuid4()).replace('-', '')
            for child in item.get('children') or []:
                if isinstance(child, dict):
                    self._ensure_item_ids([child])
            for col in item.get('columns') or []:
                if isinstance(col, dict):
                    self._ensure_item_ids(col.get('children') or [])
            for tab in item.get('items') or []:
                if isinstance(tab, dict):
                    self._ensure_item_ids(tab.get('children') or [])

    def _normalize_form_items(self, items: List[Dict[str, Any]]) -> None:
        """归一化 regList / options 等配置，兼容模型常见错误写法。"""
        for item in items:
            if not isinstance(item, dict):
                continue
            self._normalize_single_form_item(item)
            for child in item.get('children') or []:
                if isinstance(child, dict):
                    self._normalize_form_items([child])
            for col in item.get('columns') or []:
                if isinstance(col, dict):
                    self._normalize_form_items(col.get('children') or [])
            for tab in item.get('items') or []:
                if isinstance(tab, dict):
                    self._normalize_form_items(tab.get('children') or [])

    def _normalize_single_form_item(self, item: Dict[str, Any]) -> None:
        props = item.setdefault('props', {})
        if not isinstance(props, dict):
            props = {}
            item['props'] = props

        for rule in item.get('rules') or []:
            if not isinstance(rule, dict):
                continue
            if rule.get('required') and not props.get('required'):
                props['required'] = True
            pattern = rule.get('pattern')
            if pattern:
                self._append_reg_list(
                    item,
                    str(pattern),
                    str(rule.get('message') or '格式不正确'),
                )

        for key in ('pattern', 'regex', 'regExp', 'reg'):
            pattern_val = props.pop(key, None)
            if pattern_val:
                message_val = str(
                    props.pop(f'{key}Message', None)
                    or props.pop('patternMessage', None)
                    or '格式不正确',
                )
                self._append_reg_list(item, str(pattern_val), message_val)

        reg_list = item.get('regList')
        if isinstance(reg_list, list):
            normalized_regs: List[Dict[str, str]] = []
            for reg in reg_list:
                if not isinstance(reg, dict):
                    continue
                pattern = str(reg.get('pattern', '') or '').strip()
                message = str(reg.get('message', '') or '').strip()
                if pattern and message:
                    normalized_regs.append({'pattern': pattern, 'message': message})
            item['regList'] = normalized_regs or None
            if not item['regList']:
                item.pop('regList', None)

        component_type = str(item.get('type', '') or '')
        if component_type == 'zq-tabs':
            self._normalize_zq_tabs_container(item)
        elif component_type == 'zq-collapse':
            self._normalize_zq_collapse_container(item)
        elif component_type == 'tabs':
            self._normalize_element_tabs_container(item)
        elif component_type in SELECT_OPTION_TYPES:
            options = item.get('options')
            if isinstance(options, list) and options:
                item['options'] = self._normalize_options(options)
                data_source = item.get('dataSource')
                if isinstance(data_source, dict):
                    ds_type = str(data_source.get('type', '') or '').lower()
                    if ds_type in ('', 'static'):
                        item.pop('dataSource', None)
            elif not options and isinstance(item.get('dataSource'), dict):
                ds_type = str(item['dataSource'].get('type', '') or '').lower()
                if ds_type in ('', 'static'):
                    item.pop('dataSource', None)

    def _normalize_zq_tabs_container(self, item: Dict[str, Any]) -> None:
        props = item.setdefault('props', {})
        if not isinstance(props, dict):
            props = {}
            item['props'] = props
        if props.get('vertical') is None:
            props['vertical'] = False
        if not str(props.get('width') or '').strip():
            props['width'] = 'fit-content'
        for invalid_key in ('tabPosition', 'type', 'stretch', 'closable', 'addable', 'editable'):
            props.pop(invalid_key, None)

        tab_items = item.get('items')
        if not isinstance(tab_items, list):
            tab_items = []
            item['items'] = tab_items

        orphan_children = item.pop('children', None)
        if isinstance(orphan_children, list) and orphan_children:
            if not tab_items:
                tab_items.append({
                    'label': '页签1',
                    'name': '1',
                    'icon': '',
                    'children': orphan_children,
                })
            elif isinstance(tab_items[0], dict):
                first_children = tab_items[0].setdefault('children', [])
                if isinstance(first_children, list):
                    first_children.extend(orphan_children)

        used_names: set = set()
        for index, tab in enumerate(tab_items):
            if not isinstance(tab, dict):
                continue
            label = tab.get('label') or tab.get('title')
            tab['label'] = str(label).strip() if label else f'页签{index + 1}'
            tab.pop('title', None)

            name = str(tab.get('name') or '').strip()
            if not name or name in used_names:
                name = str(index + 1)
                while name in used_names:
                    name = f'{name}_{index + 1}'
            tab['name'] = name
            used_names.add(name)

            icon = str(tab.get('icon') or '').strip()
            if icon and not icon.startswith('lucide:'):
                icon = f'lucide:{icon}'
            tab['icon'] = icon

            if not isinstance(tab.get('children'), list):
                tab['children'] = []

    def _normalize_zq_collapse_container(self, item: Dict[str, Any]) -> None:
        """规范化 zq-collapse：单面板，字段在 children，补齐 props。"""
        props = item.setdefault('props', {})
        if not isinstance(props, dict):
            props = {}
            item['props'] = props

        if not str(props.get('title') or '').strip():
            title = item.get('label') or item.get('title') or '折叠面板'
            props['title'] = str(title).strip() or '折叠面板'
        if props.get('defaultExpanded') is None:
            props['defaultExpanded'] = True
        variant = str(props.get('variant') or '').strip()
        if variant not in ('border', 'background', 'plain'):
            props['variant'] = 'border'
        arrow = str(props.get('arrowPosition') or '').strip()
        if arrow not in ('left', 'right'):
            props['arrowPosition'] = 'left'
        # Element collapse 专用属性不应出现在 zq-collapse
        props.pop('accordion', None)

        children = item.get('children')
        if not isinstance(children, list):
            children = []
            item['children'] = children

        # AI 误用 items[] 时，合并到 children
        panel_items = item.pop('items', None)
        if isinstance(panel_items, list) and panel_items:
            for panel in panel_items:
                if not isinstance(panel, dict):
                    continue
                panel_children = panel.get('children')
                if isinstance(panel_children, list) and panel_children:
                    children.extend(panel_children)
                if not str(props.get('title') or '').strip():
                    panel_title = panel.get('title') or panel.get('label')
                    if panel_title:
                        props['title'] = str(panel_title).strip()

        item['children'] = children

    def _normalize_element_tabs_container(self, item: Dict[str, Any]) -> None:
        props = item.setdefault('props', {})
        if not isinstance(props, dict):
            props = {}
            item['props'] = props
        if props.get('tabPosition') is None:
            props['tabPosition'] = 'top'

        tab_items = item.get('items')
        if not isinstance(tab_items, list):
            tab_items = []
            item['items'] = tab_items

        orphan_children = item.pop('children', None)
        if isinstance(orphan_children, list) and orphan_children:
            if not tab_items:
                tab_items.append({
                    'label': '页签1',
                    'name': '1',
                    'children': orphan_children,
                })
            elif isinstance(tab_items[0], dict):
                first_children = tab_items[0].setdefault('children', [])
                if isinstance(first_children, list):
                    first_children.extend(orphan_children)

        used_names: set = set()
        for index, tab in enumerate(tab_items):
            if not isinstance(tab, dict):
                continue
            label = tab.get('label') or tab.get('title')
            tab['label'] = str(label).strip() if label else f'页签{index + 1}'
            tab.pop('title', None)
            name = str(tab.get('name') or '').strip()
            if not name or name in used_names:
                name = str(index + 1)
                while name in used_names:
                    name = f'{name}_{index + 1}'
            tab['name'] = name
            used_names.add(name)
            tab.pop('icon', None)
            if not isinstance(tab.get('children'), list):
                tab['children'] = []

    @staticmethod
    def _append_reg_list(item: Dict[str, Any], pattern: str, message: str) -> None:
        pattern = pattern.strip()
        if not pattern:
            return
        reg_list = item.setdefault('regList', [])
        if not isinstance(reg_list, list):
            reg_list = []
            item['regList'] = reg_list
        for existing in reg_list:
            if isinstance(existing, dict) and existing.get('pattern') == pattern:
                return
        reg_list.append({
            'pattern': pattern,
            'message': message or '格式不正确',
        })

    @staticmethod
    def _normalize_options(options: List[Any]) -> List[Dict[str, Any]]:
        normalized: List[Dict[str, Any]] = []
        for index, opt in enumerate(options):
            if not isinstance(opt, dict):
                if opt is None:
                    continue
                normalized.append({'label': str(opt), 'value': opt})
                continue
            label = opt.get('label')
            value = opt.get('value')
            if label is None and value is not None:
                label = str(value)
            if value is None and label is not None:
                value = label
            if label is None:
                label = f'选项{index + 1}'
            if value is None:
                value = label
            entry: Dict[str, Any] = {
                'label': str(label),
                'value': value,
            }
            children = opt.get('children')
            if isinstance(children, list) and children:
                entry['children'] = TextToFormUINode._normalize_options(children)
            normalized.append(entry)
        return normalized
