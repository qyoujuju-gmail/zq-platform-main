"""MCP 调用审计。"""
from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from ai_platform.models.mcp import McpCallLog
from app.database import AsyncSessionLocal

logger = logging.getLogger(__name__)


def summarize_args(args: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    args = args or {}
    summary: Dict[str, Any] = {}
    for key in (
        "form_code",
        "form_name",
        "pk",
        "keyword",
        "query",
        "application_id",
        "db_connection",
        "db_config",
        "schema_name",
        "database",
        "model_id",
        "if_exists",
        "form_type",
        "main_table",
        "title",
        "path",
        "url",
        "owner",
        "repo",
    ):
        if key in args and args[key] not in (None, ""):
            val = args[key]
            if isinstance(val, str) and len(val) > 120:
                summary[key] = val[:120] + "…"
            else:
                summary[key] = val
    if isinstance(args.get("filters"), dict):
        summary["filter_keys"] = list(args["filters"].keys())[:20]
    if isinstance(args.get("values"), dict):
        summary["value_keys"] = list(args["values"].keys())[:30]
    # 通用：最多记录 12 个顶层键名，避免把敏感全文写入审计
    if not summary and args:
        summary["arg_keys"] = list(args.keys())[:12]
    table_configs = args.get("table_configs")
    if isinstance(table_configs, list):
        names: List[str] = []
        for item in table_configs[:30]:
            if not isinstance(item, dict):
                continue
            name = item.get("tableName") or item.get("table_name") or ""
            if name:
                names.append(str(name))
        if names:
            summary["table_names"] = names
        summary["table_count"] = len(table_configs)
        main = next(
            (t for t in table_configs if isinstance(t, dict) and t.get("type") == "main"),
            None,
        )
        if not isinstance(main, dict):
            main = next((t for t in table_configs if isinstance(t, dict)), None)
        if isinstance(main, dict):
            meta = main.get("meta") if isinstance(main.get("meta"), dict) else {}
            if "db_connection" not in summary and "db_config" not in summary:
                db_name = meta.get("dbName") or ""
                if db_name:
                    summary["db_connection"] = db_name
            if "schema_name" not in summary and meta.get("schema"):
                summary["schema_name"] = meta.get("schema")
            if "database" not in summary and meta.get("database"):
                summary["database"] = meta.get("database")
    return summary


async def write_log(
    *,
    user_id: str,
    tool_name: str,
    risk: str,
    ok: bool,
    latency_ms: int,
    error_code: str = "",
    args: Optional[Dict[str, Any]] = None,
    source: str = "platform",
    server_code: str = "",
    agent_id: Optional[str] = None,
) -> None:
    try:
        async with AsyncSessionLocal() as db:
            db.add(
                McpCallLog(
                    user_id=user_id or None,
                    tool_name=tool_name,
                    risk=risk,
                    ok=ok,
                    latency_ms=int(latency_ms or 0),
                    error_code=error_code or "",
                    argument_summary=summarize_args(args),
                    source=source or "platform",
                    server_code=server_code or "",
                    agent_id=agent_id or None,
                )
            )
            await db.commit()
    except Exception:  # noqa: BLE001
        logger.warning("写入 MCP 调用日志失败", exc_info=True)
