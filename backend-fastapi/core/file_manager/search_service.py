#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
文件管理全局搜索（跨方言纯 SQL）

可见性预过滤与 AccessService 对齐：用 parent_id 后代集合，禁止名称 path 前缀
（根目录同名文件夹 path 会跨用户碰撞）。分页后 batch_resolve 兜底。
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

from sqlalchemy import and_, case, false, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql import ColumnElement

from app.db_dialect import (
    case_insensitive_like,
    case_insensitive_prefix_like,
    escape_like,
)
from core.file_manager.access_service import AccessService, AccessResult
from core.file_manager.collaborator_model import FileCollaborator
from core.file_manager.model import FileManager

# 与前端 media-types.ts / file-preview.ts 对齐的扩展名分组
FILE_KIND_EXTS: Dict[str, Set[str]] = {
    "image": {
        "bmp", "gif", "ico", "jpeg", "jpg", "png", "svg", "tiff", "tif",
        "webp", "heic", "heif",
    },
    "video": {
        "3gp", "avi", "flv", "m4v", "mkv", "mov", "mp4", "ogv", "webm", "wmv",
    },
    "audio": {
        "aac", "flac", "m4a", "mp3", "oga", "ogg", "opus", "wav", "weba", "wma",
    },
    "doc": {
        "doc", "docm", "docx", "dot", "dotm", "dotx", "epub", "odt", "ott",
        "pages", "rtf", "wps", "wpt",
        "csv", "et", "ett", "numbers", "ods", "ots", "xls", "xlsb", "xlsm",
        "xlsx", "xlt", "xltm", "xltx",
        "dps", "dpt", "key", "odp", "otp", "pot", "potm", "potx",
        "pps", "ppsm", "ppsx", "ppt", "pptm", "pptx",
        "pdf", "djvu", "oxps", "xps",
        # 常见文本也归「文档」（与「我的文档」分类库一致；打开仍可走代码编辑器）
        "txt", "md", "markdown", "text",
    },
    "code": {
        "bash", "c", "cfg", "cjs", "cmake", "conf", "cpp", "cs", "css", "cts",
        "dockerfile", "editorconfig", "env", "fish", "gitignore", "go",
        "graphql", "h", "hpp", "htm", "html", "ini", "java", "js", "json",
        "jsx", "kt", "less", "log", "lua", "makefile", "markdown", "md", "mdx",
        "mjs", "mts", "php", "pl", "prettierrc", "proto", "ps1", "py", "r",
        "rb", "rs", "sass", "scala", "scss", "sh", "sql", "styl", "svelte",
        "swift", "toml", "ts", "tsx", "txt", "vue", "xhtml", "xml", "yaml",
        "yml", "zsh",
    },
    "archive": {
        "7z", "bz2", "gz", "rar", "tar", "tgz", "xz", "zip",
    },
}

VALID_SCOPES = frozenset({"all", "mine", "shared"})
VALID_SORTS = frozenset({"relevance", "updated_desc", "name_asc", "size_desc"})
VALID_KINDS = frozenset(FILE_KIND_EXTS.keys()) | {"other"}
# 防止极端目录树拖垮查询；超出后仍靠 batch_resolve 兜底，但 SQL 预过滤可能偏严
MAX_VISIBLE_IDS = 20000
IN_CHUNK = 500


@dataclass
class SearchParams:
    q: str
    scope: str = "all"
    type: Optional[str] = None  # file | folder
    file_kind: Optional[str] = None
    updated_after: Optional[datetime] = None
    updated_before: Optional[datetime] = None
    size_min: Optional[int] = None
    size_max: Optional[int] = None
    sort: str = "relevance"
    page: int = 1
    page_size: int = 20


class FileSearchService:
    """全局文件名搜索"""

    @classmethod
    async def search(
        cls,
        db: AsyncSession,
        *,
        user_id: Optional[str],
        is_superuser: bool = False,
        params: SearchParams,
    ) -> Tuple[
        List[FileManager],
        int,
        Dict[str, List[Dict[str, str]]],
        Dict[str, AccessResult],
        Dict[str, str],
    ]:
        """
        返回 (items, total, breadcrumbs_map, access_map, layout_hints)。
        layout_hints: file_id → mine|shared，供前端定位到正确视图。
        """
        q = (params.q or "").strip()
        if not q:
            return [], 0, {}, {}, {}

        scope = params.scope if params.scope in VALID_SCOPES else "all"
        sort = params.sort if params.sort in VALID_SORTS else "relevance"
        page = max(1, params.page)
        page_size = max(1, min(100, params.page_size))

        conditions: List[Any] = [
            FileManager.is_deleted == False,  # noqa: E712
            FileManager.deleted_at.is_(None),
            case_insensitive_like(FileManager.name, q),
        ]

        if params.type in ("file", "folder"):
            conditions.append(FileManager.type == params.type)

        # 文件夹类型与扩展名分组互斥；避免 type=folder + fileKind 导致恒空
        if params.type != "folder":
            kind_clause = cls._file_kind_clause(params.file_kind)
            if kind_clause is not None:
                conditions.append(kind_clause)

        if params.updated_after is not None:
            conditions.append(FileManager.sys_update_datetime >= params.updated_after)
        if params.updated_before is not None:
            conditions.append(FileManager.sys_update_datetime <= params.updated_before)
        if params.size_min is not None:
            conditions.append(
                and_(FileManager.type == "file", FileManager.size >= params.size_min)
            )
        if params.size_max is not None:
            conditions.append(
                and_(FileManager.type == "file", FileManager.size <= params.size_max)
            )

        # 可见性（超管跳过）
        if not is_superuser:
            if not user_id:
                return [], 0, {}, {}, {}
            visibility = await cls._build_visibility_clause(
                db, user_id=user_id, scope=scope
            )
            if visibility is None:
                return [], 0, {}, {}, {}
            conditions.append(visibility)

        order_by = cls._build_order_by(q, sort)

        count_q = select(func.count(FileManager.id)).where(*conditions)
        total = (await db.execute(count_q)).scalar() or 0

        # 可见性以 SQL 预过滤为准；此处用标准 offset/limit，避免 over-fetch 导致跨页错位
        offset = (page - 1) * page_size
        query = (
            select(FileManager)
            .where(*conditions)
            .order_by(*order_by)
            .offset(offset)
            .limit(page_size)
        )
        rows = list((await db.execute(query)).scalars().all())

        access_map = await AccessService.batch_resolve(
            db, rows, user_id, is_superuser=is_superuser
        )
        # 权限兜底：极少数边界项剔除（不回填，保持分页稳定）
        items = [
            item
            for item in rows
            if is_superuser
            or (access_map.get(item.id) and access_map[item.id].can_view)
        ]
        item_access = {i.id: access_map[i.id] for i in items if i.id in access_map}

        # 一次加载祖先，同时生成面包屑与 layout_hint
        breadcrumbs_map, layout_hints = await cls._build_breadcrumbs_and_hints(
            db,
            items,
            user_id=user_id,
            is_superuser=is_superuser,
            access_map=item_access,
        )
        return items, total, breadcrumbs_map, item_access, layout_hints

    @classmethod
    def _file_kind_clause(cls, file_kind: Optional[str]) -> Optional[ColumnElement]:
        if not file_kind or file_kind not in VALID_KINDS:
            return None
        if file_kind == "other":
            known: Set[str] = set()
            for exts in FILE_KIND_EXTS.values():
                known |= exts
            return and_(
                FileManager.type == "file",
                or_(
                    FileManager.file_ext.is_(None),
                    FileManager.file_ext == "",
                    ~func.lower(
                        func.replace(FileManager.file_ext, ".", "")
                    ).in_(list(known)),
                ),
            )
        exts = list(FILE_KIND_EXTS[file_kind])
        dotted = [f".{e}" for e in exts]
        return and_(
            FileManager.type == "file",
            or_(
                func.lower(FileManager.file_ext).in_(exts),
                func.lower(FileManager.file_ext).in_(dotted),
            ),
        )

    @classmethod
    async def _collect_descendant_ids(
        cls,
        db: AsyncSession,
        root_ids: Sequence[str],
    ) -> Set[str]:
        """按 parent_id BFS 收集文件夹子树全部节点 ID（含根）。跨方言安全。"""
        roots = [i for i in root_ids if i]
        if not roots:
            return set()
        collected: Set[str] = set(roots)
        frontier: List[str] = list(roots)
        while frontier:
            next_frontier: List[str] = []
            for i in range(0, len(frontier), IN_CHUNK):
                chunk = frontier[i : i + IN_CHUNK]
                result = await db.execute(
                    select(FileManager.id).where(
                        FileManager.parent_id.in_(chunk),
                        FileManager.is_deleted == False,  # noqa: E712
                        FileManager.deleted_at.is_(None),
                    )
                )
                for (cid,) in result.all():
                    if cid not in collected:
                        collected.add(cid)
                        next_frontier.append(cid)
            if len(collected) >= MAX_VISIBLE_IDS:
                break
            frontier = next_frontier
        return collected

    @classmethod
    def _id_in_clause(cls, ids: Sequence[str]) -> ColumnElement:
        id_list = list({i for i in ids if i})
        if not id_list:
            return false()
        if len(id_list) <= IN_CHUNK:
            return FileManager.id.in_(id_list)
        # 过大时拆 OR，避免部分方言 IN 过长
        parts = [
            FileManager.id.in_(id_list[i : i + IN_CHUNK])
            for i in range(0, len(id_list), IN_CHUNK)
        ]
        return or_(*parts)

    @classmethod
    async def _build_visibility_clause(
        cls,
        db: AsyncSession,
        *,
        user_id: str,
        scope: str,
    ) -> Optional[ColumnElement]:
        """构造可见性 OR；无任何可见范围时返回 None。"""
        # 我创建的
        mine_parts: List[ColumnElement] = [
            FileManager.sys_creator_id == user_id,
        ]

        # 我拥有的文件夹子树（协作者上传到我目录的文件）——用 parent_id 后代，不用 path
        owned_folder_rows = await db.execute(
            select(FileManager.id).where(
                FileManager.type == "folder",
                FileManager.sys_creator_id == user_id,
                FileManager.is_deleted == False,  # noqa: E712
                FileManager.deleted_at.is_(None),
            )
        )
        owned_folder_ids = [row[0] for row in owned_folder_rows.all()]
        owned_tree_ids = await cls._collect_descendant_ids(db, owned_folder_ids)
        if owned_tree_ids:
            mine_parts.append(cls._id_in_clause(list(owned_tree_ids)))

        mine_clause = or_(*mine_parts)

        if scope == "mine":
            return mine_clause

        # ACL 命中节点及其文件夹子树
        dept_ids = await AccessService.get_user_dept_ids(db, user_id)
        acl_result = await db.execute(
            select(FileCollaborator.file_id).where(
                FileCollaborator.is_deleted == False,  # noqa: E712
                AccessService.subject_match_clause(user_id, dept_ids),
            ).distinct()
        )
        acl_ids = [row[0] for row in acl_result.all()]

        acl_visible_ids: Set[str] = set()
        if acl_ids:
            acl_folder_ids: List[str] = []
            # 分片 IN，避免 ACL 很多时部分方言参数/长度限制
            for i in range(0, len(acl_ids), IN_CHUNK):
                chunk = acl_ids[i : i + IN_CHUNK]
                acl_nodes = await db.execute(
                    select(FileManager.id, FileManager.type).where(
                        FileManager.id.in_(chunk),
                        FileManager.is_deleted == False,  # noqa: E712
                        FileManager.deleted_at.is_(None),
                    )
                )
                for nid, ntype in acl_nodes.all():
                    if ntype == "folder":
                        acl_folder_ids.append(nid)
                    else:
                        acl_visible_ids.add(nid)
            if acl_folder_ids:
                acl_visible_ids |= await cls._collect_descendant_ids(
                    db, acl_folder_ids
                )

        shared_parts: List[ColumnElement] = []
        if acl_visible_ids:
            shared_parts.append(cls._id_in_clause(list(acl_visible_ids)))

        # 公开节点（仅自身，不继承）。
        # 注意：不把全部 is_system 节点放入候选集——多数用户对系统目录
        # batch_resolve 为 deny，会导致 total 虚高与分页空洞。
        # 系统目录内容仍可通过「我创建的 / ACL / 公开」命中。
        shared_parts.append(FileManager.is_public == True)  # noqa: E712

        if not shared_parts:
            if scope == "shared":
                return None
            return mine_clause

        if scope == "shared":
            return and_(
                or_(*shared_parts),
                or_(
                    FileManager.sys_creator_id.is_(None),
                    FileManager.sys_creator_id != user_id,
                ),
            )

        # all
        return or_(mine_clause, *shared_parts)

    @classmethod
    def _build_order_by(cls, q: str, sort: str):
        null_time_last = case(
            (FileManager.sys_update_datetime.is_(None), 1),
            else_=0,
        )
        if sort == "updated_desc":
            return (
                null_time_last.asc(),
                FileManager.sys_update_datetime.desc(),
                FileManager.name.asc(),
            )
        if sort == "name_asc":
            return (FileManager.name.asc(),)
        if sort == "size_desc":
            type_order = case((FileManager.type == "folder", 1), else_=0)
            return (
                type_order.asc(),
                FileManager.size.desc(),
                FileManager.name.asc(),
            )
        escaped = escape_like(q.strip())
        prefix_rank = case(
            (
                case_insensitive_prefix_like(
                    FileManager.name, escaped, already_escaped=True
                ),
                0,
            ),
            else_=1,
        )
        return (
            prefix_rank.asc(),
            null_time_last.asc(),
            FileManager.sys_update_datetime.desc(),
            FileManager.name.asc(),
        )

    @classmethod
    async def _build_breadcrumbs_and_hints(
        cls,
        db: AsyncSession,
        items: Sequence[FileManager],
        *,
        user_id: Optional[str],
        is_superuser: bool,
        access_map: Dict[str, AccessResult],
    ) -> Tuple[Dict[str, List[Dict[str, str]]], Dict[str, str]]:
        """一次加载祖先：生成面包屑 + layout_hint。"""
        if not items:
            return {}, {}

        by_id = await AccessService._load_ancestors(db, list(items))
        breadcrumbs: Dict[str, List[Dict[str, str]]] = {}
        hints: Dict[str, str] = {}

        for item in items:
            chain_ids = AccessService._ancestor_chain_ids(item, by_id)
            crumbs: List[Dict[str, str]] = []
            for nid in reversed(chain_ids[1:]):
                node = by_id.get(nid)
                if node:
                    crumbs.append({"id": node.id, "name": node.name})
            breadcrumbs[item.id] = crumbs

            if is_superuser:
                hints[item.id] = "mine"
                continue
            access = access_map.get(item.id)
            if access and access.permission == "owner":
                hints[item.id] = "mine"
                continue
            # 祖先文件夹由我创建 → 属于我的空间（协作者上传到我目录）
            if user_id and any(
                (by_id.get(nid) and by_id[nid].sys_creator_id == user_id)
                for nid in chain_ids[1:]
            ):
                hints[item.id] = "mine"
                continue
            # 我的文件根下直接创建的文件（无父目录）
            if (
                user_id
                and item.sys_creator_id == user_id
                and not item.parent_id
            ):
                hints[item.id] = "mine"
                continue
            # 注意：不可仅凭 sys_creator_id==我 判 mine。
            # 我上传到他人共享目录的文件应定位到「与我共享」。
            hints[item.id] = "shared"

        return breadcrumbs, hints
