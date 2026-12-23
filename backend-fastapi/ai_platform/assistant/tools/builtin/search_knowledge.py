"""search_knowledge 工具"""
from __future__ import annotations

from typing import Any, Dict

from ai_platform.assistant.protocol import AssistantContext
from ai_platform.assistant.tools.base import BaseAssistantTool


class SearchKnowledgeTool(BaseAssistantTool):
    name = "search_knowledge"
    description = (
        "在已配置的知识库中检索相关片段，用于回答制度/文档类问题。"
        "若未配置知识库则返回空结果。"
    )
    parameters = {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "检索查询语句",
            },
            "top_k": {
                "type": "integer",
                "description": "返回条数，默认 5",
                "default": 5,
            },
        },
        "required": ["query"],
    }

    async def execute(
        self, args: Dict[str, Any], ctx: AssistantContext
    ) -> Dict[str, Any]:
        kb_ids = ctx.knowledge_base_ids or []
        if not kb_ids:
            return {
                "ok": True,
                "skipped": True,
                "reason": "no_knowledge_base_configured",
                "items": [],
            }

        query = str(args.get("query") or "").strip()
        if not query:
            return {"ok": False, "error": "empty_query", "items": []}

        top_k = int(args.get("top_k") or 5)
        top_k = max(1, min(top_k, 10))

        # 使用独立 session，避免 RetrievalService 内部 commit 污染请求会话
        try:
            from app.database import AsyncSessionLocal
            from ai_platform.knowledge.services.retrieval_service import (
                RetrievalService,
            )

            async with AsyncSessionLocal() as kb_db:
                service = RetrievalService(kb_db)
                results = await service.retrieve(
                    query=query,
                    knowledge_base_ids=kb_ids,
                    top_k=top_k,
                )
                items = []
                for r in results:
                    content = RetrievalService.get_context_content(r)
                    items.append(
                        {
                            "content": content,
                            "score": getattr(r, "score", None),
                            "document_name": getattr(r, "document_name", None)
                            or "",
                            "knowledge_base_id": getattr(
                                r, "knowledge_base_id", None
                            )
                            or "",
                        }
                    )
        except Exception as exc:  # noqa: BLE001
            return {"ok": False, "error": str(exc), "items": []}

        return {"ok": True, "query": query, "count": len(items), "items": items}
