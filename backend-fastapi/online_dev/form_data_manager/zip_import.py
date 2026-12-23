#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
表单数据 ZIP 附件导入：安全解压、定位唯一 xlsx、构建附件 basename 索引。
"""
from __future__ import annotations

import io
import os
import shutil
import tempfile
import unicodedata
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


# 压缩包与解压防护上限
MAX_ZIP_BYTES = 500 * 1024 * 1024  # 500MB 压缩包
MAX_UNCOMPRESSED_BYTES = 2 * 1024 * 1024 * 1024  # 2GB 解压后总量
MAX_ZIP_ENTRIES = 20_000
MAX_SINGLE_MEMBER_BYTES = 500 * 1024 * 1024  # 单文件 500MB

SKIP_DIR_PREFIXES = ("__macosx/",)
# 解压后不纳入附件索引的系统垃圾文件
SKIP_ATTACHMENT_NAMES = frozenset({
    ".ds_store",
    "thumbs.db",
    "desktop.ini",
    ".gitkeep",
})


class ZipImportError(Exception):
    """ZIP 包结构或安全校验失败（全局错误，非行级）。"""


def normalize_attachment_key(filename: str) -> str:
    """附件匹配键：basename + Unicode NFC + 小写。"""
    name = os.path.basename((filename or "").replace("\\", "/").strip())
    return unicodedata.normalize("NFC", name).lower()


@dataclass
class ZipImportPackage:
    """解压后的导入包。调用方负责 close() / 上下文退出清理。"""

    temp_dir: str
    excel_path: Path
    # normalize_attachment_key -> absolute Path
    attachment_index: Dict[str, Path] = field(default_factory=dict)
    # key -> 冲突的相对路径列表
    conflicts: Dict[str, List[str]] = field(default_factory=dict)

    def close(self) -> None:
        if self.temp_dir and os.path.isdir(self.temp_dir):
            shutil.rmtree(self.temp_dir, ignore_errors=True)
        self.temp_dir = ""

    def __enter__(self) -> "ZipImportPackage":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()

    def resolve(self, filename: str) -> Optional[Path]:
        """按 basename（大小写不敏感、NFC）查找附件路径。"""
        key = normalize_attachment_key(filename)
        if not key:
            return None
        return self.attachment_index.get(key)


def _normalize_zip_member_name(name: str) -> str:
    """统一 ZIP 内路径分隔符，并做 NFC 规范化。"""
    normalized = (name or "").replace("\\", "/")
    # ZIP 内偶发前导 ./
    while normalized.startswith("./"):
        normalized = normalized[2:]
    return unicodedata.normalize("NFC", normalized)


def _is_unsafe_zip_name(name: str) -> bool:
    normalized = _normalize_zip_member_name(name)
    if not normalized or "\x00" in normalized:
        return True
    if normalized.startswith("/") or normalized.startswith("../"):
        return True
    parts = normalized.split("/")
    if ".." in parts or "" in parts[:-1]:
        # 空段如 a//b 也拒绝（除末尾目录斜杠）
        return True
    for part in parts:
        # Windows 盘符 / 设备名（即便在 Linux 上也拒绝）
        if ":" in part:
            return True
    lower = normalized.lower()
    for prefix in SKIP_DIR_PREFIXES:
        if lower.startswith(prefix):
            return True
    return False


def _collect_xlsx_candidates(extracted_root: Path) -> List[Path]:
    candidates: List[Path] = []
    for path in extracted_root.rglob("*"):
        if not path.is_file():
            continue
        if path.suffix.lower() != ".xlsx":
            continue
        # 跳过隐藏路径、Office 临时锁文件
        if any(part.startswith(".") for part in path.parts):
            continue
        if path.name.startswith("~$"):
            continue
        candidates.append(path)
    return sorted(candidates)


def is_zip_bytes(data: bytes) -> bool:
    """通过魔数判断是否为 ZIP（含 xlsx 容器，调用方需结合扩展名区分）。"""
    return bool(data) and data[:2] == b"PK"


def is_xlsx_bytes(data: bytes) -> bool:
    """
    判断是否为 Excel 工作簿（.xlsx 本身是 ZIP）。
    需同时存在 [Content_Types].xml 与 xl/workbook.xml，
    避免附件 ZIP 根目录碰巧含 Content_Types 时被误判。
    """
    if not is_zip_bytes(data):
        return False
    try:
        with zipfile.ZipFile(io.BytesIO(data), "r") as zf:
            has_content_types = False
            has_workbook = False
            for name in zf.namelist():
                normalized = _normalize_zip_member_name(name).lstrip("/")
                if normalized == "[Content_Types].xml":
                    has_content_types = True
                elif normalized == "xl/workbook.xml":
                    has_workbook = True
                if has_content_types and has_workbook:
                    return True
    except zipfile.BadZipFile:
        return False
    return False


def _pick_unique_xlsx(candidates: List[Path], root: Path) -> Path:
    if not candidates:
        raise ZipImportError("ZIP 包内未找到 .xlsx 文件")
    if len(candidates) == 1:
        return candidates[0]

    root_xlsx = [p for p in candidates if p.parent == root]
    if len(root_xlsx) == 1:
        return root_xlsx[0]
    if len(root_xlsx) > 1:
        names = ", ".join(p.name for p in root_xlsx)
        raise ZipImportError(f"ZIP 根目录存在多个 .xlsx 文件，请只保留一个：{names}")

    rels = ", ".join(str(p.relative_to(root)) for p in candidates[:10])
    raise ZipImportError(f"ZIP 包内存在多个 .xlsx 文件，请只保留一个：{rels}")


def _build_attachment_index(
    root: Path,
    excel_path: Path,
) -> Tuple[Dict[str, Path], Dict[str, List[str]]]:
    index: Dict[str, Path] = {}
    conflicts: Dict[str, List[str]] = {}

    for path in root.rglob("*"):
        if not path.is_file():
            continue
        if path == excel_path:
            continue
        # 跳过其它 spreadsheet（已在唯一 xlsx 校验阶段处理）
        if path.suffix.lower() == ".xlsx":
            continue
        rel = str(path.relative_to(root)).replace("\\", "/")
        if _is_unsafe_zip_name(rel):
            continue
        key = normalize_attachment_key(path.name)
        if not key or key in SKIP_ATTACHMENT_NAMES:
            continue
        if key in index:
            existing_rel = str(index[key].relative_to(root)).replace("\\", "/")
            conflicts.setdefault(key, [existing_rel]).append(rel)
            continue
        if key in conflicts:
            conflicts[key].append(rel)
            continue
        index[key] = path

    # 有冲突的 basename 从可用索引中移除
    for key in list(conflicts.keys()):
        index.pop(key, None)

    return index, conflicts


def unpack_import_zip(zip_bytes: bytes) -> ZipImportPackage:
    """
    安全解压 ZIP，定位唯一 xlsx 并构建附件索引。

    Raises:
        ZipImportError: 结构不合法或触发安全限制
    """
    if not zip_bytes:
        raise ZipImportError("ZIP 文件为空")
    if len(zip_bytes) > MAX_ZIP_BYTES:
        raise ZipImportError(
            f"ZIP 文件过大（最大 {MAX_ZIP_BYTES // (1024 * 1024)}MB）"
        )

    temp_dir = tempfile.mkdtemp(prefix="form_import_zip_")
    try:
        zip_path = Path(temp_dir) / "upload.zip"
        zip_path.write_bytes(zip_bytes)

        extract_root = Path(temp_dir) / "extracted"
        extract_root.mkdir(parents=True, exist_ok=True)
        extract_root_resolved = extract_root.resolve()

        try:
            with zipfile.ZipFile(zip_path, "r") as zf:
                infos = zf.infolist()
                if len(infos) > MAX_ZIP_ENTRIES:
                    raise ZipImportError(
                        f"ZIP 内文件数量过多（最多 {MAX_ZIP_ENTRIES} 个）"
                    )

                total_uncompressed = 0
                for info in infos:
                    name = _normalize_zip_member_name(info.filename or "")
                    if info.is_dir() or not name or name.endswith("/"):
                        continue
                    if _is_unsafe_zip_name(name):
                        continue
                    # 声明大小仅作初筛；真实体积在写出时再累计
                    declared = info.file_size or 0
                    if declared > MAX_SINGLE_MEMBER_BYTES:
                        raise ZipImportError(
                            f"ZIP 内文件过大：{os.path.basename(name)}"
                        )
                    total_uncompressed += declared
                    if total_uncompressed > MAX_UNCOMPRESSED_BYTES:
                        raise ZipImportError("ZIP 解压后体积超过限制")

                actual_uncompressed = 0
                for info in infos:
                    name = _normalize_zip_member_name(info.filename or "")
                    if info.is_dir() or not name or name.endswith("/"):
                        continue
                    if _is_unsafe_zip_name(name):
                        continue
                    # 二次校验压缩比（zip bomb）
                    if info.compress_size and info.file_size > 0:
                        ratio = info.file_size / max(info.compress_size, 1)
                        if ratio > 100 and info.file_size > 50 * 1024 * 1024:
                            raise ZipImportError(
                                f"ZIP 内可疑高压缩比文件：{os.path.basename(name)}"
                            )
                    target = (extract_root / name).resolve()
                    try:
                        target.relative_to(extract_root_resolved)
                    except ValueError as e:
                        raise ZipImportError(f"非法路径：{name}") from e
                    target.parent.mkdir(parents=True, exist_ok=True)

                    written = 0
                    with zf.open(info, "r") as src, open(target, "wb") as dst:
                        while True:
                            chunk = src.read(1024 * 1024)
                            if not chunk:
                                break
                            written += len(chunk)
                            if written > MAX_SINGLE_MEMBER_BYTES:
                                raise ZipImportError(
                                    f"ZIP 内文件过大：{os.path.basename(name)}"
                                )
                            actual_uncompressed += len(chunk)
                            if actual_uncompressed > MAX_UNCOMPRESSED_BYTES:
                                raise ZipImportError("ZIP 解压后体积超过限制")
                            dst.write(chunk)
        except zipfile.BadZipFile as e:
            raise ZipImportError("无效的 ZIP 文件") from e
        except RuntimeError as e:
            # 加密 ZIP 等
            raise ZipImportError(f"无法解压 ZIP 文件：{e}") from e

        excel_path = _pick_unique_xlsx(_collect_xlsx_candidates(extract_root), extract_root)
        attachment_index, conflicts = _build_attachment_index(extract_root, excel_path)

        if conflicts:
            detail_parts = []
            for key, paths in list(conflicts.items())[:5]:
                detail_parts.append(f"{key}: {', '.join(paths)}")
            raise ZipImportError(
                "ZIP 内存在同名附件（不同路径），请保证文件名唯一："
                + "; ".join(detail_parts)
            )

        return ZipImportPackage(
            temp_dir=temp_dir,
            excel_path=excel_path,
            attachment_index=attachment_index,
            conflicts=conflicts,
        )
    except Exception:
        shutil.rmtree(temp_dir, ignore_errors=True)
        raise


def is_template_hint_cell(cell_value: Any) -> bool:
    """判断是否为导入模板中的提示示例单元格。"""
    if cell_value is None:
        return False
    text = str(cell_value).strip()
    if not text:
        return False
    lower = text.lower()
    return (
        "示例数据" in text
        or "请删除此行" in text
        or ("填写" in text and "文件名" in text)
        or ("ZIP" in text and "文件名" in text and "分号" in text)
        or "sample data" in lower
        or "delete this row" in lower
        or ("filename" in lower and ("zip" in lower or "semicolon" in lower))
        or ("attachment" in lower and "filename" in lower)
    )


def split_attachment_names(cell_value: Any) -> List[str]:
    """按 ; / ； 拆分附件文件名（去重保序，大小写不敏感）。"""
    if cell_value is None or is_template_hint_cell(cell_value):
        return []
    text = str(cell_value).strip()
    if not text:
        return []
    parts: List[str] = []
    seen: set[str] = set()
    for chunk in text.replace("；", ";").split(";"):
        name = os.path.basename(chunk.strip().replace("\\", "/"))
        name = unicodedata.normalize("NFC", name)
        if not name or "\x00" in name:
            continue
        key = normalize_attachment_key(name)
        if key in seen:
            continue
        seen.add(key)
        parts.append(name)
    return parts
