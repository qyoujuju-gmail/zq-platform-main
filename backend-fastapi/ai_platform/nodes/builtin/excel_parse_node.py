"""
Excel 解析节点

将平台已上传的 .xlsx 文件按配置解析为结构化数据，供下游节点使用。
"""
import asyncio
import logging
import time
from typing import Any, Dict

from ..base import BaseNode, NodeContext, NodeResult
from ..registry import NodeRegistry
from utils.excel_parse import ExcelParseConfig, ExcelParseEngine
from utils.excel_parse_content import load_excel_content

logger = logging.getLogger(__name__)

PARSE_CONFIG_FIELDS = [
    "parse_mode", "sheet", "multi_sheet_strategy", "header_row",
    "data_start_row", "header_mode", "key_column", "value_column",
    "skip_empty_rows", "trim_cells", "data_only", "max_rows",
    "column_mappings", "ranges", "validate", "output_mode",
    "text_format", "include_meta", "include_errors",
]


def build_parse_config(node_config: Dict[str, Any]) -> ExcelParseConfig:
    config_dict: Dict[str, Any] = {}
    for key in PARSE_CONFIG_FIELDS:
        if key in node_config and node_config[key] is not None:
            config_dict[key] = node_config[key]
    return ExcelParseConfig.from_dict(config_dict)


@NodeRegistry.register
class ExcelParseNode(BaseNode):
    """Excel 解析节点"""

    node_type = "excel_parse"
    node_name = "Excel 解析"
    node_category = "data_process"
    node_icon = "file-spreadsheet"
    node_description = "解析 Excel 文件为结构化数据（支持 file_id / URL / 字节变量）"

    inputs = [
        {"name": "file_id", "type": "string", "description": "文件 ID（平台上传）"},
        {"name": "file_url", "type": "string", "description": "文件 URL（可选）"},
        {"name": "file_variable", "type": "string", "description": "字节/base64 变量（可选）"},
    ]

    outputs = [
        {
            "name": "excel_parse_result",
            "type": "object",
            "description": "解析结果",
        },
    ]

    def execute(self, context: NodeContext) -> NodeResult:
        return NodeResult(success=False, error="Excel 解析节点必须异步执行")

    async def execute_async(self, context: NodeContext) -> NodeResult:
        start = time.time()
        db = context.db_session
        if not db:
            return NodeResult(success=False, error="数据库会话不可用")

        try:
            file_content, load_err = await load_excel_content(db, context, self.config)
            if load_err or not file_content:
                return NodeResult(
                    success=False,
                    error=load_err or "无法加载 Excel 文件",
                    elapsed_time=int((time.time() - start) * 1000),
                )

            parse_config = build_parse_config(self.config)

            timeout = int(self.config.get("timeout") or 60)
            loop = asyncio.get_event_loop()
            try:
                parse_result = await asyncio.wait_for(
                    loop.run_in_executor(
                        None,
                        lambda: ExcelParseEngine().parse(
                            file_content.content,
                            parse_config,
                            file_id=file_content.file_id,
                            file_name=file_content.file_name,
                            file_size=file_content.file_size,
                        ),
                    ),
                    timeout=timeout,
                )
            except asyncio.TimeoutError:
                return NodeResult(
                    success=False,
                    error=f"Excel 解析超时（{timeout} 秒）",
                    elapsed_time=int((time.time() - start) * 1000),
                )

            if not parse_result.success:
                return NodeResult(
                    success=False,
                    error=parse_result.error_message or "Excel 解析失败",
                    elapsed_time=int((time.time() - start) * 1000),
                )

            output_variable = self.config.get("output_variable", "excel_parse_result")
            meta_variable = (self.config.get("meta_variable") or "").strip()
            payload = ExcelParseEngine.build_output_payload(parse_result, parse_config)

            output_variables: Dict[str, Any] = {output_variable: payload}
            if meta_variable and parse_result.meta:
                output_variables[meta_variable] = parse_result.meta

            elapsed = int((time.time() - start) * 1000)
            return NodeResult(
                success=True,
                output=payload,
                output_variables=output_variables,
                metadata={"meta": parse_result.meta},
                elapsed_time=elapsed,
            )
        except Exception as exc:
            logger.exception("Excel 解析节点执行失败: %s", exc)
            return NodeResult(
                success=False,
                error=str(exc),
                elapsed_time=int((time.time() - start) * 1000),
            )
