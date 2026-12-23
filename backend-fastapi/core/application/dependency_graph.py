#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""应用包依赖图与拓扑排序"""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Set, Tuple

import json

from core.application.package_constants import (
    IMPORT_LEVELS,
    RESOURCE_AGENT,
    RESOURCE_AI_WORKFLOW,
    RESOURCE_DATA_SOURCE,
    RESOURCE_DICT,
    RESOURCE_FORM,
    RESOURCE_KNOWLEDGE_BASE,
    RESOURCE_PAGE,
    RESOURCE_SCHEDULER_JOB,
)


def make_ref(resource_type: str, code: str) -> str:
    return f"{resource_type}:{code}"


def parse_ref(ref: str) -> Tuple[str, str]:
    if ":" not in ref:
        return "", ref
    resource_type, code = ref.split(":", 1)
    return resource_type, code


def _collect_form_nested_refs(
    node: Any,
    *,
    print_codes: Set[str],
    dict_codes: Set[str],
    data_source_codes: Set[str],
    form_codes: Set[str],
) -> None:
    """从表单 list/form/views 配置中收集跨资源编码引用"""
    if isinstance(node, list):
        for item in node:
            _collect_form_nested_refs(
                item,
                print_codes=print_codes,
                dict_codes=dict_codes,
                data_source_codes=data_source_codes,
                form_codes=form_codes,
            )
        return
    if not isinstance(node, dict):
        return
    action_config = node.get("actionConfig")
    if isinstance(action_config, dict):
        for raw in action_config.get("printTemplateCodes") or []:
            c = str(raw or "").strip()
            if c:
                print_codes.add(c)
    props = node.get("props")
    if isinstance(props, dict):
        for raw in props.get("actionPrintTemplateCodes") or []:
            c = str(raw or "").strip()
            if c:
                print_codes.add(c)

    dict_code = (node.get("dictCode") or "").strip()
    if dict_code:
        dict_codes.add(dict_code)
    ds_code = (node.get("dataSourceCode") or node.get("optionDataSourceCode") or "").strip()
    if ds_code:
        data_source_codes.add(ds_code)
    form_code = (node.get("formCode") or "").strip()
    if form_code:
        form_codes.add(form_code)

    for key in ("dataSource", "data-source"):
        raw = node.get(key)
        parsed = raw if isinstance(raw, dict) else None
        if parsed is None and isinstance(raw, str) and raw.strip().startswith("{"):
            try:
                obj = json.loads(raw)
            except Exception:
                obj = None
            if isinstance(obj, dict):
                parsed = obj
        if parsed is not None:
            _collect_form_nested_refs(
                parsed,
                print_codes=print_codes,
                dict_codes=dict_codes,
                data_source_codes=data_source_codes,
                form_codes=form_codes,
            )

    for value in node.values():
        if isinstance(value, (dict, list)):
            _collect_form_nested_refs(
                value,
                print_codes=print_codes,
                dict_codes=dict_codes,
                data_source_codes=data_source_codes,
                form_codes=form_codes,
            )


def extract_form_dependencies(payload: dict) -> List[dict]:
    deps: List[dict] = []
    code = payload.get("code")
    if not code:
        return deps
    dict_codes: Set[str] = set()
    data_source_codes: Set[str] = set()
    form_codes: Set[str] = set()
    for key in ("list_config", "form_config", "views_config"):
        _collect_form_nested_refs(
            payload.get(key),
            print_codes=set(),
            dict_codes=dict_codes,
            data_source_codes=data_source_codes,
            form_codes=form_codes,
        )
    for dict_code in sorted(dict_codes):
        deps.append({
            "from": make_ref(RESOURCE_FORM, code),
            "to": make_ref(RESOURCE_DICT, dict_code),
            "ref_type": "dictCode",
        })
    for ds_code in sorted(data_source_codes):
        deps.append({
            "from": make_ref(RESOURCE_FORM, code),
            "to": make_ref(RESOURCE_DATA_SOURCE, ds_code),
            "ref_type": "dataSourceCode",
        })
    for form_code in sorted(form_codes):
        if form_code == code:
            continue
        deps.append({
            "from": make_ref(RESOURCE_FORM, code),
            "to": make_ref(RESOURCE_FORM, form_code),
            "ref_type": "formCode",
        })
    return deps


def extract_data_source_dependencies(payload: dict) -> List[dict]:
    return []


def extract_workflow_dependencies(payload: dict) -> List[dict]:
    """社区版已移除业务工作流。"""
    return []


def extract_print_dependencies(payload: dict) -> List[dict]:
    return []



def extract_report_dependencies(payload: dict) -> List[dict]:
    return []



def extract_document_dependencies(payload: dict) -> List[dict]:
    return []



def extract_page_dependencies(payload: dict) -> List[dict]:
    deps: List[dict] = []
    code = payload.get("code")
    if not code:
        return deps
    page_config = payload.get("page_config") or {}
    seen: Set[str] = set()
    for widget in page_config.get("widgets") or []:
        if not isinstance(widget, dict):
            continue
        props = widget.get("props") or {}
        if isinstance(props, dict):
            form_code = (props.get("formCode") or "").strip()
            if form_code:
                ref = make_ref(RESOURCE_FORM, form_code)
                if ref not in seen:
                    seen.add(ref)
                    deps.append({
                        "from": make_ref(RESOURCE_PAGE, code),
                        "to": ref,
                        "ref_type": "formCode",
                    })
            opt_ds = (props.get("optionDataSourceCode") or "").strip()
            if opt_ds:
                ref = make_ref(RESOURCE_DATA_SOURCE, opt_ds)
                if ref not in seen:
                    seen.add(ref)
                    deps.append({
                        "from": make_ref(RESOURCE_PAGE, code),
                        "to": ref,
                        "ref_type": "optionDataSourceCode",
                    })
        data_source = widget.get("dataSource") or {}
        if isinstance(data_source, dict):
            ds_code = (data_source.get("dataSourceCode") or "").strip()
            if ds_code:
                ref = make_ref(RESOURCE_DATA_SOURCE, ds_code)
                if ref not in seen:
                    seen.add(ref)
                    deps.append({
                        "from": make_ref(RESOURCE_PAGE, code),
                        "to": ref,
                        "ref_type": "dataSourceCode",
                    })
    return deps


def extract_agent_dependencies(payload: dict) -> List[dict]:
    deps: List[dict] = []
    code = payload.get("code")
    if not code:
        return deps
    workflow_code = (payload.get("workflow_code") or "").strip()
    if workflow_code:
        deps.append({
            "from": make_ref(RESOURCE_AGENT, code),
            "to": make_ref(RESOURCE_AI_WORKFLOW, workflow_code),
            "ref_type": "workflow_code",
        })
    for kb_code in payload.get("knowledge_base_codes") or []:
        if kb_code:
            deps.append({
                "from": make_ref(RESOURCE_AGENT, code),
                "to": make_ref(RESOURCE_KNOWLEDGE_BASE, str(kb_code)),
                "ref_type": "knowledge_base_code",
            })
    return deps


def extract_ai_workflow_dependencies(payload: dict) -> List[dict]:
    deps: List[dict] = []
    code = payload.get("code")
    if not code:
        return deps
    definition = payload.get("definition") or {}
    seen: Set[str] = set()
    for node in definition.get("nodes") or []:
        if not isinstance(node, dict):
            continue
        node_data = node.get("data") or {}
        if not isinstance(node_data, dict):
            continue
        subflow_code = (node_data.get("subflow_code") or "").strip()
        if subflow_code:
            ref = make_ref(RESOURCE_AI_WORKFLOW, subflow_code)
            if ref not in seen:
                seen.add(ref)
                deps.append({
                    "from": make_ref(RESOURCE_AI_WORKFLOW, code),
                    "to": ref,
                    "ref_type": "subflow_code",
                })
        for kb_code in node_data.get("knowledge_base_codes") or []:
            if not kb_code:
                continue
            ref = make_ref(RESOURCE_KNOWLEDGE_BASE, str(kb_code))
            if ref not in seen:
                seen.add(ref)
                deps.append({
                    "from": make_ref(RESOURCE_AI_WORKFLOW, code),
                    "to": ref,
                    "ref_type": "knowledge_base_code",
                })
    return deps


def extract_screen_dependencies(payload: dict) -> List[dict]:
    return []



def extract_scheduler_dependencies(payload: dict) -> List[dict]:
    deps: List[dict] = []
    code = payload.get("code")
    if not code:
        return deps
    kwargs = payload.get("task_kwargs")
    if isinstance(kwargs, str) and kwargs.strip():
        try:
            kwargs = json.loads(kwargs)
        except Exception:
            kwargs = None
    if not isinstance(kwargs, dict):
        return deps
    workflow_code = (kwargs.get("workflow_code") or "").strip()
    if workflow_code:
        deps.append({
            "from": make_ref(RESOURCE_SCHEDULER_JOB, code),
            "to": make_ref(RESOURCE_AI_WORKFLOW, workflow_code),
            "ref_type": "workflow_code",
        })
    return deps


EXTRACTORS = {
    RESOURCE_FORM: extract_form_dependencies,
    RESOURCE_DATA_SOURCE: extract_data_source_dependencies,
    RESOURCE_PAGE: extract_page_dependencies,
    RESOURCE_AGENT: extract_agent_dependencies,
    RESOURCE_AI_WORKFLOW: extract_ai_workflow_dependencies,
    RESOURCE_SCHEDULER_JOB: extract_scheduler_dependencies,
}


def extract_dependencies(resource_type: str, payload: dict) -> List[dict]:
    extractor = EXTRACTORS.get(resource_type)
    if not extractor:
        return []
    return extractor(payload)


def _topo_sort_codes(
    resource_type: str,
    codes: List[str],
    dependencies: List[dict],
) -> List[str]:
    """
    对同类型资源按包内依赖拓扑排序（子资源先于父资源）。
    若存在环或外部依赖，回退为字典序，保证导入可继续。
    """
    code_set = set(codes)
    if len(codes) <= 1:
        return list(codes)

    # edge: dependency -> dependent（先导入被依赖方）
    incoming: Dict[str, int] = {c: 0 for c in codes}
    graph: Dict[str, List[str]] = {c: [] for c in codes}

    for dep in dependencies or []:
        from_ref = dep.get("from") or ""
        to_ref = dep.get("to") or ""
        from_type, from_code = parse_ref(from_ref)
        to_type, to_code = parse_ref(to_ref)
        if from_type != resource_type or to_type != resource_type:
            continue
        if from_code not in code_set or to_code not in code_set:
            continue
        if from_code == to_code:
            continue
        # to 必须先于 from
        if from_code not in graph[to_code]:
            graph[to_code].append(from_code)
            incoming[from_code] += 1

    ready = sorted([c for c, n in incoming.items() if n == 0])
    ordered: List[str] = []
    while ready:
        node = ready.pop(0)
        ordered.append(node)
        for nxt in sorted(graph.get(node) or []):
            incoming[nxt] -= 1
            if incoming[nxt] == 0:
                ready.append(nxt)
                ready.sort()

    if len(ordered) != len(codes):
        # 环：保持已排出的前缀，其余按字典序追加
        remaining = sorted(code_set - set(ordered))
        return ordered + remaining
    return ordered


def build_import_order(
    resource_index: List[dict],
    dependencies: Optional[List[dict]] = None,
) -> List[str]:
    """按 IMPORT_LEVELS 生成导入顺序列表；AI 工作流同层按 subflow 依赖拓扑排序"""
    by_type: Dict[str, List[str]] = {}
    for item in resource_index:
        rtype = item.get("type") or ""
        code = item.get("code") or ""
        if rtype and code:
            by_type.setdefault(rtype, []).append(code)

    order: List[str] = []
    for level in IMPORT_LEVELS:
        for rtype in level:
            codes = sorted(by_type.get(rtype, []))
            if rtype == RESOURCE_AI_WORKFLOW and dependencies:
                codes = _topo_sort_codes(rtype, codes, dependencies)
            for code in codes:
                order.append(make_ref(rtype, code))
    return order


def find_missing_dependencies(
    dependencies: List[dict],
    available_refs: Set[str],
) -> List[dict]:
    """找出包内缺失的依赖（仅检查包内应有资源）"""
    missing: List[dict] = []
    for dep in dependencies:
        target = dep.get("to") or ""
        if target and target not in available_refs:
            missing.append(dep)
    return missing


def collect_database_connection_codes(dependencies: List[dict]) -> Set[str]:
    """社区版不支持外部数据库连接"""
    return set()


def find_similar_connection_code_pairs(codes: Set[str]) -> List[tuple[str, str]]:
    """找出可能拼写不一致的连接编码对（编辑距离 <= 1）"""
    pairs: List[tuple[str, str]] = []
    sorted_codes = sorted(codes)
    for i, left in enumerate(sorted_codes):
        for right in sorted_codes[i + 1:]:
            if _levenshtein_at_most_one(left, right):
                pairs.append((left, right))
    return pairs


def _levenshtein_at_most_one(a: str, b: str) -> bool:
    if a == b:
        return False
    la, lb = len(a), len(b)
    if abs(la - lb) > 1:
        return False
    if la == lb:
        return sum(x != y for x, y in zip(a, b)) == 1
    if la > lb:
        a, b = b, a
        la, lb = lb, la
    i = j = diff = 0
    while i < la and j < lb:
        if a[i] == b[j]:
            i += 1
            j += 1
        else:
            diff += 1
            if diff > 1:
                return False
            j += 1
    return True


def split_blocking_missing_dependencies(
    missing: List[dict],
) -> tuple[List[dict], List[dict]]:
    """
    将缺失依赖分为：
    - blocking: 必须在包内存在的应用资源依赖
    - infra: 数据库连接等环境基础设施，可通过映射/复用解决
    """
    blocking: List[dict] = []
    infra: List[dict] = []
    for dep in missing:
        rtype, code = parse_ref(dep.get("to") or "")
        if rtype == "database_connection":
            if code and code != "default":
                infra.append(dep)
            continue
        blocking.append(dep)
    return blocking, infra


def sanitize_report_export(payload: dict) -> dict:
    """报表导出：移除 data_source_id，保留 data_source_code"""
    result = dict(payload)
    datasets = []
    for ds in result.get("datasets") or []:
        item = dict(ds)
        item.pop("data_source_id", None)
        datasets.append(item)
    result["datasets"] = datasets
    return result


def sanitize_document_export(payload: dict) -> dict:
    """文档模板：水印图片 id 不可移植"""
    result = dict(payload)
    if result.get("watermark_image_id"):
        result["_warnings"] = result.get("_warnings") or []
        result["_warnings"].append("watermark_image_id not portable")
        result["watermark_image_id"] = None
    return result


def sanitize_print_export(payload: dict) -> dict:
    """打印模板：去掉 dataset 内不可移植 ID，保留 code 引用"""
    result = dict(payload)
    datasets = []
    for ds in result.get("datasets") or []:
        if not isinstance(ds, dict):
            continue
        item = dict(ds)
        item.pop("data_source_id", None)
        item.pop("data_source_name", None)
        item.pop("form_name", None)
        item.pop("id", None)
        item.pop("template_id", None)
        datasets.append(item)
    result["datasets"] = datasets
    return result


def application_to_export_dict(app) -> dict:
    """应用元数据导出（不含 id / owner / team）"""
    return {
        "name": app.name,
        "code": app.code,
        "description": app.description or "",
        "icon": app.icon or "",
        "cover": app.cover or "",
        "app_type": app.app_type or "mixed",
        "home_path": app.home_path,
        "config": app.config or {},
        "system_menu_ids": app.system_menu_ids or [],
        "sort": app.sort or 0,
        "version": app.version or 1,
    }
