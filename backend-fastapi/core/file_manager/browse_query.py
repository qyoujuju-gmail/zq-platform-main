#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""文件浏览列表的排序 / 类型筛选（我的文件、共享、分类库共用）"""
from __future__ import annotations

from typing import Iterable, List, Optional, Sequence, Set

from sqlalchemy import case, func, or_

from core.file_manager.model import FileManager
from core.file_manager.search_service import FILE_KIND_EXTS

# 浏览筛选用的类型（与 UI「文件类型」对齐；document 别名映射到 doc）
BROWSE_FILTER_KIND_ALIASES = {
    "video": "video",
    "videos": "video",
    "image": "image",
    "images": "image",
    "audio": "audio",
    "doc": "doc",
    "document": "doc",
    "documents": "doc",
    "archive": "archive",
    "zip": "archive",
    "torrent": "torrent",
    "bt": "torrent",
}

# BT 种子不在搜索 FILE_KIND_EXTS 中，浏览筛选单独补充
BROWSE_KIND_EXTS = {
    **{k: set(v) for k, v in FILE_KIND_EXTS.items()},
    "torrent": {"torrent"},
}

BROWSE_SORT_FIELDS = frozenset(
    {"default", "name", "type", "updated", "created", "size"}
)
BROWSE_SORT_ORDERS = frozenset({"asc", "desc"})


def parse_file_kinds(raw: Optional[str | Sequence[str]]) -> Optional[List[str]]:
    """解析 fileKinds 查询参数；空 / all → None（不筛选）"""
    if raw is None:
        return None
    parts: List[str] = []
    if isinstance(raw, str):
        parts = [p.strip() for p in raw.split(",") if p.strip()]
    else:
        parts = [str(p).strip() for p in raw if str(p).strip()]
    if not parts or any(p.lower() in ("all", "全部") for p in parts):
        return None
    kinds: List[str] = []
    seen: Set[str] = set()
    for p in parts:
        key = BROWSE_FILTER_KIND_ALIASES.get(p.lower())
        if key and key not in seen and key in BROWSE_KIND_EXTS:
            seen.add(key)
            kinds.append(key)
    return kinds or None


def parse_sort(sort_by: Optional[str], sort_order: Optional[str]) -> tuple[str, str]:
    field = (sort_by or "default").strip().lower()
    order = (sort_order or "desc").strip().lower()
    if field not in BROWSE_SORT_FIELDS:
        field = "default"
    if order not in BROWSE_SORT_ORDERS:
        order = "desc"
    return field, order


def file_kinds_clause(kinds: Sequence[str]):
    """仅匹配指定类型文件（启用筛选时不返回文件夹）"""
    exts: Set[str] = set()
    for kind in kinds:
        exts |= BROWSE_KIND_EXTS.get(kind, set())
    if not exts:
        return None
    ext_list = list(exts)
    dotted = [f".{e}" for e in ext_list]
    return and_file_type_ext(ext_list, dotted)


def parse_file_exts(raw: Optional[str | Sequence[str]]) -> Optional[List[str]]:
    """解析 fileExts（逗号分隔扩展名，不含点）；空 → None"""
    if raw is None:
        return None
    parts: List[str] = []
    if isinstance(raw, str):
        parts = [p.strip() for p in raw.split(",") if p.strip()]
    else:
        parts = [str(p).strip() for p in raw if str(p).strip()]
    exts: List[str] = []
    seen: Set[str] = set()
    for p in parts:
        key = p.lower().lstrip(".")
        if key and key not in seen and "/" not in key:
            seen.add(key)
            exts.append(key)
    return exts or None


def parse_file_basenames(raw: Optional[str | Sequence[str]]) -> Optional[List[str]]:
    """解析 fileBasenames（Dockerfile / Makefile 等无扩展名文件）"""
    if raw is None:
        return None
    parts: List[str] = []
    if isinstance(raw, str):
        parts = [p.strip() for p in raw.split(",") if p.strip()]
    else:
        parts = [str(p).strip() for p in raw if str(p).strip()]
    names: List[str] = []
    seen: Set[str] = set()
    for p in parts:
        key = p.lower().lstrip(".")
        if key and key not in seen and "/" not in key:
            seen.add(key)
            names.append(key)
    return names or None


def editor_tree_filter_clause(
    exts: Sequence[str],
    basenames: Optional[Sequence[str]] = None,
):
    """
    编辑器左侧树筛选：始终包含文件夹，文件按扩展名 / 特殊文件名匹配。
    与 file_kinds 不同——kinds 筛选用时不返回文件夹。
    """
    from sqlalchemy import and_

    ext_list = [e.lower().lstrip(".") for e in exts if e]
    dotted = [f".{e}" for e in ext_list]
    file_clauses = []
    if ext_list:
        file_clauses.append(
            and_(
                FileManager.type == "file",
                or_(
                    func.lower(FileManager.file_ext).in_(ext_list),
                    func.lower(FileManager.file_ext).in_(dotted),
                ),
            )
        )
    if basenames:
        bare = [b.lower().lstrip(".") for b in basenames if b]
        dotted_names = [f".{b}" for b in bare]
        if bare:
            file_clauses.append(
                and_(
                    FileManager.type == "file",
                    or_(
                        func.lower(FileManager.name).in_(bare),
                        func.lower(FileManager.name).in_(dotted_names),
                    ),
                )
            )
    if not file_clauses:
        return None
    return or_(FileManager.type == "folder", *file_clauses)


def and_file_type_ext(ext_list: List[str], dotted: List[str]):
    from sqlalchemy import and_

    return and_(
        FileManager.type == "file",
        or_(
            func.lower(FileManager.file_ext).in_(ext_list),
            func.lower(FileManager.file_ext).in_(dotted),
        ),
    )


def build_browse_order_by(sort_by: str, sort_order: str):
    """文件夹始终置顶；再按选定字段排序。"""
    ascending = sort_order == "asc"
    type_order = case((FileManager.type == "folder", 0), else_=1)

    def orient(column):
        return column.asc() if ascending else column.desc()

    null_update_last = case(
        (FileManager.sys_update_datetime.is_(None), 1),
        else_=0,
    )
    null_create_last = case(
        (FileManager.sys_create_datetime.is_(None), 1),
        else_=0,
    )

    if sort_by == "name":
        return (
            type_order.asc(),
            orient(func.lower(FileManager.name)),
            FileManager.id.asc(),
        )
    if sort_by == "type":
        return (
            type_order.asc(),
            orient(func.lower(func.coalesce(FileManager.file_ext, ""))),
            orient(func.lower(FileManager.name)),
        )
    if sort_by == "size":
        return (
            type_order.asc(),
            orient(func.coalesce(FileManager.size, 0)),
            orient(func.lower(FileManager.name)),
        )
    if sort_by == "updated":
        return (
            type_order.asc(),
            null_update_last.asc(),
            orient(FileManager.sys_update_datetime),
            orient(func.lower(FileManager.name)),
        )
    if sort_by == "created":
        return (
            type_order.asc(),
            null_create_last.asc(),
            orient(FileManager.sys_create_datetime),
            orient(func.lower(FileManager.name)),
        )
    # default / 综合：文件夹优先，再按更新时间（无则创建时间）
    stamp = func.coalesce(
        FileManager.sys_update_datetime,
        FileManager.sys_create_datetime,
    )
    return (
        type_order.asc(),
        case((stamp.is_(None), 1), else_=0).asc(),
        orient(stamp),
        orient(func.lower(FileManager.name)),
    )


def sort_items_in_memory(
    items: Iterable[FileManager],
    sort_by: str,
    sort_order: str,
) -> List[FileManager]:
    """共享根等已在内存中的列表排序（文件夹始终置顶）"""
    ascending = sort_order == "asc"
    rows = list(items)

    def name_key(item: FileManager) -> str:
        return (item.name or "").lower()

    def ext_key(item: FileManager) -> str:
        return (item.file_ext or "").lower()

    def size_key(item: FileManager) -> int:
        return int(item.size or 0)

    def updated_key(item: FileManager) -> float:
        dt = item.sys_update_datetime or item.sys_create_datetime
        return dt.timestamp() if dt else 0.0

    def created_key(item: FileManager) -> float:
        dt = item.sys_create_datetime
        return dt.timestamp() if dt else 0.0

    key_fn = {
        "name": name_key,
        "type": ext_key,
        "size": size_key,
        "updated": updated_key,
        "created": created_key,
        "default": updated_key,
    }.get(sort_by, updated_key)

    folders = [x for x in rows if x.type == "folder"]
    files = [x for x in rows if x.type != "folder"]
    folders.sort(key=lambda x: (key_fn(x), name_key(x)), reverse=not ascending)
    files.sort(key=lambda x: (key_fn(x), name_key(x)), reverse=not ascending)
    return folders + files


def filter_items_by_kinds(
    items: Iterable[FileManager],
    kinds: Optional[Sequence[str]],
) -> List[FileManager]:
    if not kinds:
        return list(items)
    exts: Set[str] = set()
    for kind in kinds:
        exts |= {e.lower() for e in BROWSE_KIND_EXTS.get(kind, set())}
    result: List[FileManager] = []
    for item in items:
        if item.type != "file":
            continue
        raw = (item.file_ext or "").lower().lstrip(".")
        if raw in exts:
            result.append(item)
    return result
