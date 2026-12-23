"""
内置 Platform Copilot Agent

独立于 AgentService / WorkflowService，仅复用 LLMService。
最终回答走真实 chat_stream，保证悬浮窗可逐字流式展示。
"""
from __future__ import annotations

import asyncio
import json
import logging
import time
from typing import Any, AsyncIterator, Dict, List

from ai_platform.assistant.protocol import AssistantContext, AssistantEvent
from ai_platform.assistant.tools.registry import ToolRegistry
from ai_platform.services.llm_service import LLMService
from ai_platform.utils.llm_errors import llm_error_code, llm_error_to_user_message

logger = logging.getLogger(__name__)

DEFAULT_SYSTEM_PROMPT = """你是 ZQ 平台的全局 AI 助手（Platform Copilot）。
职责：帮助用户理解平台功能、定位菜单、解答当前页面相关问题，以及在配置了知识库时检索文档。
规则：
1. 优先使用工具获取准确信息，不要编造菜单路径或权限。
2. 用户要「打开/去/跳转」某功能时：先 search_menus 确认 path，再调用 open_page；前端会自动打开，不要只口述路径让用户自己点。
3. search_menus / open_page 返回的 path 必须原样使用。子应用菜单会带 /app/{应用编码} 前缀（如 /app/crm/form-render/cheliang），去掉前缀会 404。
4. 若只是列举多个菜单供用户选择（尚未确定打开哪一个）：在回答里用 Markdown 链接写出，格式必须为 [菜单标题](/path)，例如 [车辆管理](/app/crm/form-render/cheliangguanli)。不要只写「标题 (/path)」纯文本；用户点击链接即可打开。
5. 回答简洁、可操作；仅说明用途时可提菜单标题，真正跳转优先走 open_page；列举候选项时用第 4 条的可点击链接。
6. open_page 仅支持站内路径；若工具返回 skipped/forbidden/invalid_path，如实说明，不要假装已打开。
7. 若工具返回空结果，如实说明并给出下一步建议。
8. 使用与用户相同的语言回答。
9. 不要伪造权限；不要直接执行删改数据；不要输出整表敏感明细。
10. 每次正常回答结束时，必须追加 2～4 条下一步建议（每条不超过 18 字，可直接当作用户下一句发送）。
   正文里不要再写「可以做什么」之类的列表；建议只放在下面标记块中（标记名必须原样输出）：
<<<SUGGESTIONS>>>
帮我筛选待审核的
这个表单怎么新增
<<<END>>>
   仅当用户只是打招呼/说谢谢且无需继续时，可省略该标记块。
"""

FORM_RUNTIME_PROMPT = """
## 在线表单运行页规则
当前用户位于已发布的在线表单运行页。
1. 回答表单用途、字段含义、操作方式、权限前，先调用 get_form_runtime_meta（可配合 describe_page）。
2. 列表筛选请求：先确认可筛字段，再调用 propose_list_filters；工具成功后前端会自动应用筛选。
3. 用户要「新增/创建/填报」时：调用 open_form_add（可带 values）；或直接 propose_form_fill。
   列表页会自动打开新增，无需让用户手动点新增按钮。
4. 已在新增/编辑页预填：调用 propose_form_fill；仅建议值，前端确认后写入，不会自动保存。
5. 打开某条记录详情/编辑：调用 open_page（form_code + mode=view|edit + record_id）；有明确 path 也可直接传 path。
6. 只依据工具返回的字段与权限回答，不要编造不存在的字段或按钮。
7. 表单页建议优先给可执行短句，例如「帮我筛选待审核的」「帮我新增一条」「打开这条详情」。
"""

MAX_TOOL_ROUNDS = 6


class BuiltinPlatformAgent:
    id = "builtin.platform"
    name = "平台助手"

    async def stream(self, ctx: AssistantContext) -> AsyncIterator[AssistantEvent]:
        start = time.time()
        llm = LLMService(ctx.db)
        tools = ToolRegistry.list_llm_tools()

        system_prompt = DEFAULT_SYSTEM_PROMPT
        if ctx.system_prompt_override:
            # 自定义提示追加到默认规则之后，避免丢掉工具/安全约束
            system_prompt = (
                f"{DEFAULT_SYSTEM_PROMPT}\n\n## 额外说明\n{ctx.system_prompt_override}"
            )
        page = ctx.page_context or {}
        if page:
            system_prompt += (
                "\n\n## 当前页面上下文\n"
                f"- path: {page.get('page_path') or page.get('path') or ''}\n"
                f"- title: {page.get('page_title') or page.get('title') or ''}\n"
                f"- menu: {page.get('menu_name') or ''}\n"
                f"- application_id: {page.get('application_id') or page.get('appId') or ''}\n"
                f"- page_type: {page.get('page_type') or ''}\n"
                f"- form_code: {page.get('form_code') or page.get('formCode') or ''}\n"
                f"- form_name: {page.get('form_name') or ''}\n"
                f"- view_id: {page.get('view_id') or page.get('viewId') or ''}\n"
                f"- view_type: {page.get('view_type') or ''}\n"
                f"- view_name: {page.get('view_name') or ''}\n"
                f"- mode: {page.get('mode') or ''}\n"
                f"- record_id: {page.get('record_id') or page.get('recordId') or ''}\n"
            )
            page_type = str(page.get("page_type") or "")
            form_code = page.get("form_code") or page.get("formCode")
            if page_type == "online_form_runtime" or form_code:
                system_prompt += FORM_RUNTIME_PROMPT

        messages: List[Dict[str, Any]] = [{"role": "system", "content": system_prompt}]
        for h in ctx.history or []:
            if h.get("role") in ("user", "assistant") and h.get("content"):
                messages.append({"role": h["role"], "content": h["content"]})
        messages.append({"role": "user", "content": ctx.message})

        yield AssistantEvent(
            type="message_start", data={"conversation_id": ctx.conversation_id}
        )

        total_tokens = 0
        reasoning_steps: List[Dict[str, Any]] = []
        final_answer = ""

        try:
            for _round_idx in range(MAX_TOOL_ROUNDS):
                accumulated = ""
                pending_tool_calls = None
                round_tokens = 0

                async for chunk in llm.chat_stream(
                    model_id=ctx.model_id,
                    messages=messages,
                    temperature=0.7,
                    max_tokens=2048,
                    tools=tools,
                    tool_choice="auto",
                ):
                    if chunk.content:
                        accumulated += chunk.content
                        # 工具轮也可能夹带少量文本；先推送，若最终是 tool_calls 前端仍可显示过程
                        yield AssistantEvent(type="delta", content=chunk.content)
                        # 让出事件循环，便于 SSE 及时刷出
                        await asyncio.sleep(0)

                    # DeepSeek/OpenAI 流式常在末尾再发一个仅含 usage 的 finished chunk，
                    # 不能用空 tool_calls 覆盖本轮已解析到的工具调用。
                    if chunk.tool_calls:
                        pending_tool_calls = chunk.tool_calls
                    if chunk.total_tokens:
                        round_tokens = chunk.total_tokens

                if round_tokens:
                    total_tokens += round_tokens

                if pending_tool_calls:
                    assistant_tool_msg: Dict[str, Any] = {
                        "role": "assistant",
                        "content": accumulated or "",
                        "tool_calls": [tc.to_dict() for tc in pending_tool_calls],
                    }
                    messages.append(assistant_tool_msg)

                    for tc in pending_tool_calls:
                        yield AssistantEvent(
                            type="tool_start",
                            content=tc.name,
                            data={
                                "tool": tc.name,
                                "arguments": tc.arguments,
                                "tool_call_id": tc.id,
                            },
                        )
                        tool = ToolRegistry.get(tc.name)
                        if not tool:
                            result = {"ok": False, "error": f"unknown_tool:{tc.name}"}
                        else:
                            try:
                                result = await tool.execute(tc.arguments or {}, ctx)
                            except Exception as exc:  # noqa: BLE001
                                logger.exception("tool execute failed: %s", tc.name)
                                result = {"ok": False, "error": str(exc)}

                        reasoning_steps.append(
                            {
                                "type": "tool_call",
                                "content": tc.name,
                                "tool": tc.name,
                                "params": tc.arguments,
                                "arguments": tc.arguments,
                                "result": result,
                                "status": "completed",
                            }
                        )
                        yield AssistantEvent(
                            type="tool_result",
                            content=tc.name,
                            data={
                                "tool": tc.name,
                                "tool_call_id": tc.id,
                                "result": result,
                            },
                        )
                        messages.append(
                            {
                                "role": "tool",
                                "tool_call_id": tc.id,
                                "name": tc.name,
                                "content": json.dumps(result, ensure_ascii=False),
                            }
                        )
                    continue

                final_answer = accumulated
                if not final_answer.strip():
                    final_answer = "抱歉，这次没有生成有效回复，请换个问法再试一次。"
                    yield AssistantEvent(type="delta", content=final_answer)
                break
            else:
                if not final_answer:
                    final_answer = "已达到工具调用轮次上限，请换种方式提问。"
                    yield AssistantEvent(type="delta", content=final_answer)

            elapsed = int((time.time() - start) * 1000)
            yield AssistantEvent(
                type="message_end",
                content=final_answer,
                data={
                    "conversation_id": ctx.conversation_id,
                    "tokens_used": total_tokens,
                    "elapsed_time": elapsed,
                    "reasoning_steps": reasoning_steps,
                },
            )
        except Exception as exc:  # noqa: BLE001
            logger.exception("BuiltinPlatformAgent failed")
            user_message = llm_error_to_user_message(exc)
            yield AssistantEvent(
                type="error",
                content=user_message,
                data={
                    "error": user_message,
                    "error_code": llm_error_code(exc),
                },
            )
