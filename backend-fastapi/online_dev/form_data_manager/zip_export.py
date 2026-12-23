#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
表单数据 ZIP 附件导出：解析 fileId、唯一命名、打包与导入格式一致的 ZIP。
"""
from __future__ import annotations

import ast
import io
import json
import os
import re
import unicodedata
import zipfile
from typing import Any, Dict, List, Optional


# 与 zip_import 量级对齐
MAX_EXPORT_ATTACHMENTS = 20_000
MAX_EXPORT_ATTACHMENT_BYTES = 500 * 1024 * 1024  # 单文件
MAX_EXPORT_ATTACHMENTS_TOTAL_BYTES = 2 * 1024 * 1024 * 1024  # 附件总量


class ZipExportError(Exception):
    """ZIP 导出失败（全局错误）。"""


_PYTHON_LIST_RE = re.compile(r"^\[.*\]$", re.DOTALL)


def _ids_from_sequence(items) -> List[str]:
    """从 list/tuple（或 JSON 解析后的 list）提取 fileId。"""
    ids: List[str] = []
    for v in items or []:
        if v is None:
            continue
        if isinstance(v, dict):
            vid = v.get("id")
            if vid is not None and str(vid).strip():
                ids.append(str(vid).strip())
            continue
        s = str(v).strip()
        if s:
            ids.append(s)
    return ids


def parse_stored_file_ids(value: Any) -> List[str]:
    """
    解析单元格/字段中存储的文件 ID 列表。

    兼容：list、JSON 数组字符串、Python list 字面量字符串、逗号分隔、单 ID。
    """
    if value is None or value == "":
        return []

    if isinstance(value, (list, tuple)):
        return _ids_from_sequence(value)

    if isinstance(value, dict):
        # 偶发 {id: ...} 形态，尽量取 id
        vid = value.get("id")
        return [str(vid).strip()] if vid else []

    text = str(value).strip()
    if not text:
        return []

    if text.startswith("["):
        try:
            parsed = json.loads(text)
            if isinstance(parsed, list):
                return _ids_from_sequence(parsed)
        except (json.JSONDecodeError, TypeError):
            pass
        # openpyxl / str(list) 可能产出单引号字面量
        if _PYTHON_LIST_RE.match(text):
            try:
                parsed = ast.literal_eval(text)
                if isinstance(parsed, list):
                    return _ids_from_sequence(parsed)
            except (ValueError, SyntaxError):
                pass

    # 偶发单个文件对象 JSON：{"id":"..."}
    if text.startswith("{"):
        try:
            parsed = json.loads(text)
            if isinstance(parsed, dict):
                return parse_stored_file_ids(parsed)
        except (json.JSONDecodeError, TypeError):
            pass

    # 逗号分隔（部分历史数据）；避免把 UUID 中间误切——UUID 无逗号
    if "," in text and not text.startswith("{"):
        parts = [p.strip() for p in text.split(",") if p.strip()]
        if len(parts) > 1:
            return parts

    return [text]


class UniqueAttachmentNamer:
    """
    fileId → ZIP 内唯一 basename。
    同 fileId 复用；不同 fileId 同名则 a.pdf / a_2.pdf / a_3.pdf。
    """

    def __init__(self) -> None:
        self._id_to_name: Dict[str, str] = {}
        self._used_keys: Dict[str, str] = {}  # normalize_key -> basename

    @staticmethod
    def _normalize_key(name: str) -> str:
        base = os.path.basename((name or "").replace("\\", "/").strip())
        return unicodedata.normalize("NFC", base).lower()

    @staticmethod
    def _safe_basename(original_name: str, file_id: str) -> str:
        name = os.path.basename((original_name or "").replace("\\", "/").strip())
        name = unicodedata.normalize("NFC", name)
        if not name or name in (".", "..") or "\x00" in name:
            return f"{file_id}.bin"
        # 导入用 ; 分隔多附件，文件名中的分号/换行会破坏解析或 ZIP 条目
        name = (
            name.replace(";", "_")
            .replace("；", "_")
            .replace("\n", "_")
            .replace("\r", "_")
        )
        # 无扩展名时补 .bin，避免导入侧 looks_like_filename 误判为 fileId
        _stem, ext = os.path.splitext(name)
        if not ext:
            name = f"{name}.bin"
        return name

    def allocate(self, file_id: str, original_name: str) -> str:
        fid = str(file_id).strip()
        if not fid:
            raise ValueError("empty file_id")
        if fid in self._id_to_name:
            return self._id_to_name[fid]

        base = self._safe_basename(original_name, fid)
        stem, ext = os.path.splitext(base)
        if not stem:
            stem = fid

        candidate = base
        key = self._normalize_key(candidate)
        n = 2
        while key in self._used_keys:
            candidate = f"{stem}_{n}{ext}"
            key = self._normalize_key(candidate)
            n += 1

        self._used_keys[key] = candidate
        self._id_to_name[fid] = candidate
        return candidate

    def get(self, file_id: str) -> Optional[str]:
        return self._id_to_name.get(str(file_id).strip())

    @property
    def mapping(self) -> Dict[str, str]:
        return dict(self._id_to_name)


def build_export_zip(
    excel_bytes: bytes,
    files: Dict[str, bytes],
    excel_name: str = "data.xlsx",
) -> io.BytesIO:
    """
    打包与导入一致的 ZIP：根目录 excel + attachments/ 下附件。

    files: basename -> content
    """
    if not excel_bytes:
        raise ZipExportError("Excel 内容为空，无法打包 ZIP")

    if len(files) > MAX_EXPORT_ATTACHMENTS:
        raise ZipExportError(
            f"附件数量过多（最多 {MAX_EXPORT_ATTACHMENTS} 个）"
        )

    total = 0
    for name, content in files.items():
        size = len(content or b"")
        if size > MAX_EXPORT_ATTACHMENT_BYTES:
            raise ZipExportError(
                f"附件过大：{name}（最大 {MAX_EXPORT_ATTACHMENT_BYTES // (1024 * 1024)}MB）"
            )
        total += size
        if total > MAX_EXPORT_ATTACHMENTS_TOTAL_BYTES:
            raise ZipExportError("附件总体积超过限制")

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(excel_name, excel_bytes)
        for name, content in files.items():
            safe = os.path.basename(name.replace("\\", "/"))
            if not safe:
                continue
            zf.writestr(f"attachments/{safe}", content or b"")
    buf.seek(0)
    return buf


def format_attachment_cell(names: List[str]) -> str:
    """多附件用分号连接（与导入约定一致）。"""
    return ";".join(names)
