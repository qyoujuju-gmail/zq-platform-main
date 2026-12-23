"""
Word 生成节点

将 Markdown 或 docxtpl 模板渲染为 .docx，并上传至文件管理系统。
"""
import asyncio
import logging
import time
from typing import Any, Dict

from utils.excel_parse_content import resolve_config_value
from utils.word_generate import (
    WordGenerateConfig,
    WordGenerateEngine,
    ensure_docx_filename,
    load_docx_template,
    resolve_context_dict,
    resolve_markdown_content,
)

from ..base import BaseNode, NodeContext, NodeResult
from ..registry import NodeRegistry

logger = logging.getLogger(__name__)


@NodeRegistry.register
class WordGenerateNode(BaseNode):
    """Word 生成节点"""

    node_type = "word_generate"
    node_name = "Word 生成"
    node_category = "data_process"
    node_icon = "file-text"
    node_description = "生成 Word 文档（模板填充 / Markdown）"

    inputs = [
        {
            "name": "template_file_id",
            "type": "string",
            "description": "模板文件 ID（template_fill 模式）",
        },
        {
            "name": "content",
            "type": "string",
            "description": "Markdown 内容（markdown 模式）",
        },
        {
            "name": "context",
            "type": "object",
            "description": "模板变量上下文",
        },
    ]

    outputs = [
        {
            "name": "word_generate_result",
            "type": "object",
            "description": "生成结果（含 file_id）",
        },
    ]

    def execute(self, context: NodeContext) -> NodeResult:
        return NodeResult(success=False, error="Word 生成节点必须异步执行")

    async def execute_async(self, context: NodeContext) -> NodeResult:
        start = time.time()
        db = context.db_session
        if not db:
            return NodeResult(success=False, error="数据库会话不可用")

        try:
            config = WordGenerateConfig.from_dict(self.config)
            mode = config.generate_mode

            filename_expr = (self.config.get("filename") or config.filename or "").strip()
            if filename_expr and "{{" in filename_expr and hasattr(context, "resolve_template"):
                # 文件名常为 "报告_{{date}}.docx"，需整串模板渲染
                resolved_filename = context.resolve_template(filename_expr)
            elif filename_expr:
                resolved_filename = resolve_config_value(context, filename_expr) or filename_expr
            else:
                resolved_filename = config.filename
            resolved_filename = ensure_docx_filename(resolved_filename)

            title = config.title
            if title and hasattr(context, "resolve_template"):
                title = context.resolve_template(title)
            config.title = title or ""

            template_bytes = None
            markdown = ""
            tpl_context: Dict[str, Any] = {}

            if mode == "template_fill":
                template_file_id = self.config.get("template_file_id") or config.template_file_id
                file_content, load_err = await load_docx_template(
                    db, context, template_file_id
                )
                if load_err or not file_content:
                    return NodeResult(
                        success=False,
                        error=load_err or "无法加载模板文件",
                        elapsed_time=int((time.time() - start) * 1000),
                    )
                template_bytes = file_content.content
                tpl_context, ctx_err = resolve_context_dict(
                    context,
                    context_source=config.context_source,
                    context_variable=config.context_variable,
                    inline_context=config.inline_context,
                )
                if ctx_err:
                    return NodeResult(
                        success=False,
                        error=ctx_err,
                        elapsed_time=int((time.time() - start) * 1000),
                    )
            elif mode == "markdown":
                markdown, md_err = resolve_markdown_content(
                    context,
                    content_source=config.content_source,
                    content_variable=config.content_variable,
                    content_template=config.content_template,
                )
                if md_err or markdown is None:
                    return NodeResult(
                        success=False,
                        error=md_err or "Markdown 内容为空",
                        elapsed_time=int((time.time() - start) * 1000),
                    )
            else:
                return NodeResult(
                    success=False,
                    error=f"不支持的生成模式: {mode}",
                    elapsed_time=int((time.time() - start) * 1000),
                )

            timeout = int(self.config.get("timeout") or config.timeout or 60)
            loop = asyncio.get_event_loop()
            engine = WordGenerateEngine()
            try:
                result = await asyncio.wait_for(
                    loop.run_in_executor(
                        None,
                        lambda: engine.generate(
                            config,
                            markdown=markdown,
                            template_bytes=template_bytes,
                            context=tpl_context,
                            filename=resolved_filename,
                        ),
                    ),
                    timeout=timeout,
                )
            except asyncio.TimeoutError:
                return NodeResult(
                    success=False,
                    error=f"Word 生成超时（{timeout} 秒）",
                    elapsed_time=int((time.time() - start) * 1000),
                )

            if not result.success or not result.content:
                return NodeResult(
                    success=False,
                    error=result.error_message or "Word 生成失败",
                    elapsed_time=int((time.time() - start) * 1000),
                )

            from core.file_manager.service import FileManagerService

            file_record = await FileManagerService.upload_file(
                db,
                file_content=result.content,
                filename=result.file_name,
                file_size=result.file_size,
                creator_id=context.user_id or None,
                source="ai_platform",
            )

            payload = WordGenerateEngine.build_output_payload(
                result,
                file_id=file_record.id,
                file_url=file_record.url or "",
            )

            output_variable = (
                self.config.get("output_variable")
                or config.output_variable
                or "word_generate_result"
            )
            elapsed = int((time.time() - start) * 1000)
            return NodeResult(
                success=True,
                output=payload,
                output_variables={output_variable: payload},
                metadata={
                    "file_id": file_record.id,
                    "file_name": result.file_name,
                    "generate_mode": result.generate_mode,
                },
                elapsed_time=elapsed,
            )
        except Exception as exc:
            logger.exception("Word 生成节点执行失败: %s", exc)
            return NodeResult(
                success=False,
                error=str(exc),
                elapsed_time=int((time.time() - start) * 1000),
            )

    @classmethod
    def get_config_schema(cls) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "generate_mode": {
                    "type": "string",
                    "title": "生成模式",
                    "enum": ["markdown", "template_fill"],
                    "default": "markdown",
                },
                "filename": {
                    "type": "string",
                    "title": "文件名",
                    "default": "document.docx",
                },
                "output_variable": {
                    "type": "string",
                    "title": "输出变量名",
                    "default": "word_generate_result",
                },
                "template_file_id": {
                    "type": "string",
                    "title": "模板文件 ID",
                },
                "content_variable": {
                    "type": "string",
                    "title": "内容变量",
                },
                "content_template": {
                    "type": "string",
                    "title": "内容模板",
                    "format": "textarea",
                },
                "timeout": {
                    "type": "integer",
                    "title": "超时（秒）",
                    "default": 60,
                },
            },
        }
