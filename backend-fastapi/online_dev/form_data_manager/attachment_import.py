#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
表单数据导入：附件字段识别、校验与文件名→fileId 转换。
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Set, Tuple

from online_dev.form_data_manager.zip_import import (
    ZipImportPackage,
    is_template_hint_cell,
    normalize_attachment_key,
    split_attachment_names,
)

ATTACHMENT_COMPONENT_TYPES = frozenset({"file-selector", "image-selector"})

IMAGE_EXTENSIONS = frozenset({
    ".bmp", ".gif", ".ico", ".jpeg", ".jpg", ".png", ".svg", ".tiff", ".tif", ".webp",
})

# 与文件管理上传 API 保持一致，禁止可执行脚本类扩展名
BLOCKED_ATTACHMENT_EXTENSIONS = frozenset({
    ".exe", ".bat", ".cmd", ".com", ".msi", ".scr", ".pif", ".vbs", ".js", ".wsh", ".wsf",
})

# 常见等价扩展名（accept 校验时互相放行）
_ACCEPT_ALIASES = {
    ".jpg": {".jpg", ".jpeg"},
    ".jpeg": {".jpg", ".jpeg"},
    ".tif": {".tif", ".tiff"},
    ".tiff": {".tif", ".tiff"},
    ".htm": {".htm", ".html"},
    ".html": {".htm", ".html"},
}

# 看起来像文件名（含扩展名）而非平台文件 ID（UUID 通常无扩展名）
_FILENAME_EXT_RE = re.compile(
    r"\.(pdf|docx?|xlsx?|pptx?|txt|csv|zip|rar|7z|png|jpe?g|gif|webp|bmp|svg|"
    r"tiff?|mp[34]|wav|avi|mov|mkv|json|xml|html?|md|"
    # 兜底：任意 1~10 位字母数字扩展名（覆盖 dwg/apk 等）
    r"[a-z0-9]{1,10})$",
    re.IGNORECASE,
)


@dataclass
class AttachmentFieldMeta:
    field: str
    component_type: str
    multiple: bool = False
    limit: int = 9
    accept: List[str] = field(default_factory=list)
    max_size_mb: Optional[float] = None  # None = 不限制（仍受全局上传上限）


def _normalize_accept_list(raw: Any, component_type: str) -> List[str]:
    items: List[str] = []
    if isinstance(raw, str) and raw.strip():
        items = [p.strip() for p in raw.split(",") if p.strip()]
    elif isinstance(raw, (list, tuple)):
        items = [str(p).strip() for p in raw if str(p).strip()]

    normalized: List[str] = []
    for item in items:
        lower = item.lower()
        if lower.startswith("."):
            normalized.append(lower)
        elif "/" in lower:
            # mime → 粗略映射常见类型
            if lower.startswith("image/"):
                subtype = lower.split("/", 1)[1]
                if subtype == "*":
                    normalized.extend(sorted(IMAGE_EXTENSIONS))
                else:
                    normalized.append(f".{subtype.replace('jpeg', 'jpg')}")
            continue
        else:
            normalized.append(f".{lower.lstrip('.')}")

    if not normalized and component_type == "image-selector":
        return sorted(IMAGE_EXTENSIONS)
    # 去重保序，并补齐常见等价扩展名
    seen: Set[str] = set()
    result: List[str] = []
    for ext in normalized:
        aliases = _ACCEPT_ALIASES.get(ext, {ext})
        for alias in aliases:
            if alias not in seen:
                seen.add(alias)
                result.append(alias)
    return result


def flatten_list_columns(columns: Any) -> List[Dict[str, Any]]:
    """展平列表列树（兼容 type=group / children 分组列）。"""
    if not isinstance(columns, list):
        return []
    result: List[Dict[str, Any]] = []

    def walk(nodes: List[Any]):
        for node in nodes or []:
            if not isinstance(node, dict):
                continue
            children = node.get("children")
            is_group = (
                node.get("type") == "group"
                or (
                    isinstance(children, list)
                    and len(children) > 0
                    and not node.get("field")
                )
            )
            if is_group:
                walk(children or [])
                continue
            if node.get("field"):
                result.append(node)

    walk(columns)
    return result


def _accepts_extension(ext: str, accept: List[str]) -> bool:
    if not accept:
        return True
    if ext in accept:
        return True
    aliases = _ACCEPT_ALIASES.get(ext, {ext})
    return bool(aliases.intersection(accept))


def collect_attachment_fields(form_config: Dict[str, Any]) -> Dict[str, AttachmentFieldMeta]:
    """从 form_config.items 收集主表附件字段（不含子表）。"""
    result: Dict[str, AttachmentFieldMeta] = {}
    items = (form_config or {}).get("items") or []

    def traverse(item_list: List[Dict], in_sub_table: bool = False):
        for item in item_list or []:
            if not isinstance(item, dict):
                continue
            item_type = item.get("type") or ""
            field = (item.get("field") or "").strip()
            props = item.get("props") or {}

            if item_type == "sub-table":
                # 本期不支持子表附件导入
                children = item.get("children") or []
                traverse(children, in_sub_table=True)
                continue

            if item_type in ATTACHMENT_COMPONENT_TYPES and field and not in_sub_table:
                if not props.get("isVirtualField"):
                    multiple = bool(props.get("multiple"))
                    limit = props.get("limit")
                    try:
                        limit_int = int(limit) if limit is not None else (9 if multiple else 1)
                    except (TypeError, ValueError):
                        limit_int = 9 if multiple else 1
                    if not multiple:
                        limit_int = 1
                    max_size = props.get("maxSize")
                    try:
                        max_size_mb = float(max_size) if max_size is not None else None
                    except (TypeError, ValueError):
                        max_size_mb = None
                    # 与前端组件默认一致（file-selector 100MB / image-selector 10MB）
                    if max_size_mb is None:
                        max_size_mb = 10.0 if item_type == "image-selector" else 100.0
                    result[field] = AttachmentFieldMeta(
                        field=field,
                        component_type=item_type,
                        multiple=multiple,
                        limit=max(1, limit_int),
                        accept=_normalize_accept_list(props.get("accept"), item_type),
                        max_size_mb=max_size_mb,
                    )

            if item.get("columns"):
                for col in item["columns"]:
                    if isinstance(col, dict):
                        traverse(col.get("children") or [], in_sub_table)
            if item.get("items"):
                for sub in item["items"]:
                    if isinstance(sub, dict):
                        traverse(sub.get("children") or [], in_sub_table)
            if item.get("children"):
                traverse(item.get("children") or [], in_sub_table)

    traverse(items)
    return result


def looks_like_filename(value: Any) -> bool:
    """判断单元格是否像附件文件名（而非平台 fileId）。"""
    if value is None or is_template_hint_cell(value):
        return False
    names = split_attachment_names(value)
    if not names:
        text = str(value).strip()
        if not text:
            return False
        names = [os.path.basename(text.replace("\\", "/"))]
    for name in names:
        if "/" in name or "\\" in name:
            return True
        if _FILENAME_EXT_RE.search(name):
            return True
    return False


def should_resolve_attachment_from_zip(
    value: Any,
    package: Optional[ZipImportPackage],
) -> bool:
    """
    是否应按 ZIP 内文件名解析该附件单元格。

    - 明显像文件名 → 是
    - ZIP 包存在且拆分后的每个名字都能在包内命中 → 是（覆盖无扩展名等边界）
    - 否则视为已有 fileId，不强制从包解析
    """
    if looks_like_filename(value):
        return True
    if package is None:
        return False
    names = split_attachment_names(value)
    if not names:
        return False
    return all(package.resolve(n) is not None for n in names)


def validate_attachment_names(
    names: List[str],
    meta: AttachmentFieldMeta,
    package: Optional[ZipImportPackage],
) -> Optional[str]:
    """
    校验附件文件名列表。
    返回错误信息；通过则返回 None。
    """
    if not names:
        return None

    if package is None:
        return "附件字段请使用 ZIP 导入（Excel + 附件），不能仅上传 Excel 并填写文件名"

    if len(names) > meta.limit:
        return f"附件数量超过限制（最多 {meta.limit} 个）"

    if not meta.multiple and len(names) > 1:
        return "该附件字段为单选，只能填写一个文件名"

    for name in names:
        ext = os.path.splitext(name)[1].lower()
        if ext in BLOCKED_ATTACHMENT_EXTENSIONS:
            return f"附件「{name}」类型不允许上传"

        if not _accepts_extension(ext, meta.accept):
            allowed = ", ".join(meta.accept)
            return f"附件「{name}」类型不允许（允许：{allowed}）"

        path = package.resolve(name)
        if path is None:
            return f"未找到附件「{name}」"

        size = path.stat().st_size
        if meta.max_size_mb is not None and meta.max_size_mb > 0:
            max_bytes = meta.max_size_mb * 1024 * 1024
            if size > max_bytes:
                return (
                    f"附件「{name}」超过大小限制"
                    f"（{meta.max_size_mb:g}MB）"
                )

        # 与文件管理上传 API 全局上限对齐（服务直调不会走 HTTP 校验）
        try:
            from app.config import settings

            max_upload = int(
                getattr(settings, "FILE_MAX_UPLOAD_SIZE", 500 * 1024 * 1024)
            )
        except Exception:  # pragma: no cover
            max_upload = 500 * 1024 * 1024
        if size > max_upload:
            max_mb = max_upload / (1024 * 1024)
            return f"附件「{name}」超过系统上传大小限制（{max_mb:.0f}MB）"

    return None


async def resolve_attachment_value(
    names: List[str],
    meta: AttachmentFieldMeta,
    package: ZipImportPackage,
    upload_cache: Dict[str, str],
    upload_fn,
) -> Tuple[Any, Optional[str]]:
    """
    将文件名解析为 fileId（单选字符串 / 多选列表）。

    upload_fn: async (path, filename) -> file_id
    upload_cache: normalize_attachment_key(name) -> file_id
    """
    err = validate_attachment_names(names, meta, package)
    if err:
        return None, err
    if not names:
        return ([] if meta.multiple else None), None

    ids: List[str] = []
    for name in names:
        key = normalize_attachment_key(name)
        if key in upload_cache:
            ids.append(upload_cache[key])
            continue
        path = package.resolve(name)
        if path is None:
            return None, f"未找到附件「{name}」"
        try:
            file_id = await upload_fn(path, path.name)
        except Exception as e:
            return None, f"上传附件「{name}」失败：{e}"
        upload_cache[key] = file_id
        ids.append(file_id)

    if meta.multiple:
        return ids, None
    return (ids[0] if ids else None), None
