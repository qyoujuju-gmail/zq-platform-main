#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""应用包协议常量（社区版）"""
from __future__ import annotations

FORMAT_VERSION = "1.0"
PACKAGE_EXTENSION = ".zqapp"
PASSWORD_REDACTED = "__REDACTED__"

# 资源类型标识（与 manifest resource_index.type 一致）
RESOURCE_DICT = "dict"
RESOURCE_DATA_SOURCE = "data_source"
RESOURCE_FORM = "form"
RESOURCE_PAGE = "page"
RESOURCE_AI_WORKFLOW = "ai_workflow"
RESOURCE_AGENT = "agent"
RESOURCE_KNOWLEDGE_BASE = "knowledge_base"
RESOURCE_SCHEDULER_JOB = "scheduler_job"
RESOURCE_UI_CONFIG = "ui_config"
RESOURCE_MENU = "menu"

# 导入拓扑层级（同层可并行，层间有序）
IMPORT_LEVELS: list[list[str]] = [
    [RESOURCE_DICT, RESOURCE_UI_CONFIG],
    [RESOURCE_DATA_SOURCE],
    [RESOURCE_FORM],
    [RESOURCE_PAGE],
    [RESOURCE_KNOWLEDGE_BASE],
    [RESOURCE_AI_WORKFLOW],
    [RESOURCE_AGENT],
    [RESOURCE_SCHEDULER_JOB],
    [RESOURCE_MENU],
]

# 资源类型 -> ZIP 内目录名（menu 为单文件 menus.json）
RESOURCE_DIRS: dict[str, str] = {
    RESOURCE_DICT: "dicts",
    RESOURCE_DATA_SOURCE: "data_sources",
    RESOURCE_FORM: "forms",
    RESOURCE_PAGE: "pages",
    RESOURCE_AI_WORKFLOW: "ai_workflows",
    RESOURCE_AGENT: "agents",
    RESOURCE_KNOWLEDGE_BASE: "knowledge_bases",
    RESOURCE_SCHEDULER_JOB: "scheduler_jobs",
    RESOURCE_UI_CONFIG: "ui_configs",
}

ALL_RESOURCE_TYPES: list[str] = [
    RESOURCE_DICT,
    RESOURCE_DATA_SOURCE,
    RESOURCE_FORM,
    RESOURCE_PAGE,
    RESOURCE_AI_WORKFLOW,
    RESOURCE_AGENT,
    RESOURCE_KNOWLEDGE_BASE,
    RESOURCE_SCHEDULER_JOB,
    RESOURCE_UI_CONFIG,
    RESOURCE_MENU,
]

IMPORT_MODES = ("create_new", "merge", "overwrite")
RESOURCE_ACTIONS = ("import", "skip", "overwrite", "rename")
