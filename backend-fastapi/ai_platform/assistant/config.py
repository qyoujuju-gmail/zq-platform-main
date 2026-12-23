"""全局助手配置读取"""
from __future__ import annotations

from typing import Any, Dict, List

from app.config_manager import config_manager

DEFAULT_AGENT_ID = "builtin.platform"


async def get_assistant_config() -> Dict[str, Any]:
    cfg = await config_manager.get_group("ai_assistant")
    enabled_raw = str(cfg.get("enabled") or "false").strip().lower()
    enabled = enabled_raw in ("1", "true", "yes", "on")

    kb_raw = (cfg.get("knowledge_base_ids") or "").strip()
    knowledge_base_ids: List[str] = [
        x.strip() for x in kb_raw.split(",") if x.strip()
    ]

    return {
        "enabled": enabled,
        "model_id": (cfg.get("model_id") or "").strip(),
        "agent_id": (cfg.get("agent_id") or DEFAULT_AGENT_ID).strip()
        or DEFAULT_AGENT_ID,
        "knowledge_base_ids": knowledge_base_ids,
        "system_prompt": (cfg.get("system_prompt") or "").strip(),
    }
