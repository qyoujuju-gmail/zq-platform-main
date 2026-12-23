"""知识库检索 MCP 工具。"""
from __future__ import annotations

from typing import Any, Dict, List

from ai_platform.knowledge.services.knowledge_service import KnowledgeService
from ai_platform.knowledge.services.retrieval_service import RetrievalService
from ai_platform.mcp.protocol import McpCallContext, McpToolError, ToolSpec, coerce_int
from app.database import AsyncSessionLocal

SPECS: List[ToolSpec] = [
    ToolSpec(
        name="zq_search_knowledge",
        description="在当前用户有权访问的知识库中检索相关片段。可指定 knowledge_base_ids，默认检索有权限的知识库。",
        risk="read",
        parameters={
            "type": "object",
            "properties": {
                "query": {"type": "string"},
                "knowledge_base_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "知识库 ID 列表，可选",
                },
                "top_k": {"type": "integer", "default": 5},
            },
            "required": ["query"],
        },
    ),
]


async def zq_search_knowledge(
    args: Dict[str, Any], ctx: McpCallContext
) -> Dict[str, Any]:
    query = str(args.get("query") or "").strip()
    if not query:
        raise McpToolError("empty_query", "缺少 query")
    top_k = coerce_int(args.get("top_k"), 5, min_value=1, max_value=10)
    requested = args.get("knowledge_base_ids") or []
    if not isinstance(requested, list):
        requested = []

    service = KnowledgeService(ctx.db)
    user_info = {
        "user_id": ctx.user_id,
        "role_ids": ctx.role_ids,
        "dept_id": ctx.dept_id,
        "is_superuser": ctx.is_superuser,
    }
    kbs, _total = await service.get_list_with_data_scope(
        page=1, page_size=100, user_info=user_info
    )
    allowed_ids = [kb.id for kb in kbs]
    if requested:
        kb_ids = [str(x) for x in requested if str(x) in allowed_ids]
    else:
        kb_ids = allowed_ids
    if not kb_ids:
        return {"ok": True, "items": [], "reason": "no_knowledge_base"}

    async with AsyncSessionLocal() as kb_db:
        retrieval = RetrievalService(kb_db)
        results = await retrieval.retrieve(
            query=query,
            knowledge_base_ids=kb_ids,
            top_k=top_k,
        )
        items = []
        for r in results:
            content = RetrievalService.get_context_content(r)
            items.append(
                {
                    "content": (content or "")[:1200],
                    "score": getattr(r, "score", None),
                    "document_name": getattr(r, "document_name", None) or "",
                    "knowledge_base_id": getattr(r, "knowledge_base_id", None) or "",
                }
            )
    return {"ok": True, "count": len(items), "items": items}


HANDLERS = {"zq_search_knowledge": zq_search_knowledge}
