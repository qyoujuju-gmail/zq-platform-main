#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
文件管理统一权限解析（节点 ACL + 路径继承）
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Iterable, List, Optional, Sequence, Set, Tuple

from sqlalchemy import and_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from core.file_manager.collaborator_model import FileCollaborator
from core.file_manager.model import FileManager
from core.user.model import User


PERM_RANK = {"view": 1, "edit": 2, "manage": 3}
VALID_PERMISSIONS = frozenset(PERM_RANK.keys())


@dataclass(frozen=True)
class AccessResult:
    """有效权限结果"""

    permission: Optional[str]  # view | edit | manage | owner | None
    can_view: bool
    can_edit: bool
    can_manage: bool  # 管理协作者 / 重命名 / 移动 / 删除

    @classmethod
    def denied(cls) -> "AccessResult":
        return cls(permission=None, can_view=False, can_edit=False, can_manage=False)

    @classmethod
    def from_role(
        cls,
        role: Optional[str],
        *,
        is_owner: bool = False,
        is_system: bool = False,
    ) -> "AccessResult":
        if is_owner:
            if is_system:
                return cls(
                    permission="owner",
                    can_view=True,
                    can_edit=False,
                    can_manage=True,
                )
            return cls(
                permission="owner",
                can_view=True,
                can_edit=True,
                can_manage=True,
            )
        if not role or role not in PERM_RANK:
            return cls.denied()
        if is_system:
            # system 节点：协作者最多 view
            return cls(
                permission="view",
                can_view=True,
                can_edit=False,
                can_manage=False,
            )
        return cls(
            permission=role,
            can_view=True,
            can_edit=PERM_RANK[role] >= PERM_RANK["edit"],
            can_manage=PERM_RANK[role] >= PERM_RANK["manage"],
        )


def _max_perm(a: Optional[str], b: Optional[str]) -> Optional[str]:
    if a is None:
        return b
    if b is None:
        return a
    return a if PERM_RANK.get(a, 0) >= PERM_RANK.get(b, 0) else b


class AccessService:
    """文件/文件夹访问控制"""

    @classmethod
    async def get_user_dept_ids(
        cls,
        db: AsyncSession,
        user_id: Optional[str],
    ) -> List[str]:
        """用户所属部门 + 祖先部门（授权给上级部门时下级成员生效）"""
        if not user_id:
            return []
        result = await db.execute(
            select(User.dept_id).where(
                User.id == user_id,
                User.is_deleted == False,  # noqa: E712
            )
        )
        dept_id = result.scalar_one_or_none()
        if not dept_id:
            return []
        ids = [dept_id]
        try:
            from core.dept.service import DeptService

            ancestors = await DeptService.get_ancestors(db, dept_id)
            for anc in ancestors:
                if anc.id and anc.id not in ids:
                    ids.append(anc.id)
        except Exception:  # noqa: BLE001
            pass
        return ids

    @classmethod
    def subject_match_clause(cls, user_id: str, dept_ids: Sequence[str]):
        clauses = [
            and_(
                FileCollaborator.subject_type == "user",
                FileCollaborator.subject_id == user_id,
            )
        ]
        if dept_ids:
            clauses.append(
                and_(
                    FileCollaborator.subject_type == "dept",
                    FileCollaborator.subject_id.in_(list(dept_ids)),
                )
            )
        return or_(*clauses)

    @classmethod
    async def _load_ancestors(
        cls,
        db: AsyncSession,
        nodes: Sequence[FileManager],
    ) -> Dict[str, FileManager]:
        """按 parent_id 向上加载全部祖先，返回 id → FileManager"""
        by_id: Dict[str, FileManager] = {n.id: n for n in nodes if n}
        pending: Set[str] = {
            n.parent_id for n in nodes if n and n.parent_id and n.parent_id not in by_id
        }
        while pending:
            result = await db.execute(
                select(FileManager).where(
                    FileManager.id.in_(list(pending)),
                    FileManager.is_deleted == False,  # noqa: E712
                )
            )
            loaded = result.scalars().all()
            pending = set()
            for item in loaded:
                by_id[item.id] = item
                if item.parent_id and item.parent_id not in by_id:
                    pending.add(item.parent_id)
        return by_id

    @classmethod
    def _ancestor_chain_ids(
        cls,
        node: FileManager,
        by_id: Dict[str, FileManager],
    ) -> List[str]:
        """含自身的祖先链（自身在前，根在后）"""
        chain = [node.id]
        seen = {node.id}
        current = node
        while current.parent_id and current.parent_id not in seen:
            parent = by_id.get(current.parent_id)
            if not parent:
                break
            chain.append(parent.id)
            seen.add(parent.id)
            current = parent
        return chain

    @classmethod
    def _owns_ancestor(
        cls,
        user_id: Optional[str],
        chain_ids: Sequence[str],
        by_id: Dict[str, FileManager],
    ) -> bool:
        """用户是否拥有祖先文件夹（不含自身；自身所有权由调用方单独判断）"""
        if not user_id:
            return False
        for nid in chain_ids[1:]:
            ancestor = by_id.get(nid)
            if ancestor and ancestor.sys_creator_id == user_id:
                return True
        return False

    @classmethod
    async def _load_acl_map(
        cls,
        db: AsyncSession,
        node_ids: Iterable[str],
        user_id: str,
        dept_ids: Sequence[str],
    ) -> Dict[str, str]:
        """node_id → max permission from matching ACL rows"""
        ids = list({i for i in node_ids if i})
        if not ids or not user_id:
            return {}
        result = await db.execute(
            select(FileCollaborator).where(
                FileCollaborator.file_id.in_(ids),
                FileCollaborator.is_deleted == False,  # noqa: E712
                cls.subject_match_clause(user_id, dept_ids),
            )
        )
        acl: Dict[str, str] = {}
        for row in result.scalars().all():
            if row.permission not in PERM_RANK:
                continue
            acl[row.file_id] = _max_perm(acl.get(row.file_id), row.permission)
        return acl

    @classmethod
    def _acl_role_from_chain(
        cls,
        chain: Sequence[str],
        acl_map: Dict[str, str],
    ) -> Optional[str]:
        role: Optional[str] = None
        for nid in chain:
            role = _max_perm(role, acl_map.get(nid))
        return role

    @classmethod
    async def resolve(
        cls,
        db: AsyncSession,
        node: Optional[FileManager],
        user_id: Optional[str],
        is_superuser: bool = False,
        dept_ids: Optional[Sequence[str]] = None,
    ) -> AccessResult:
        if not node or getattr(node, "is_deleted", False) or getattr(node, "deleted_at", None):
            return AccessResult.denied()

        if is_superuser:
            return AccessResult.from_role(
                "manage", is_owner=True, is_system=bool(node.is_system)
            )

        # 直接所有者
        if user_id and node.sys_creator_id == user_id:
            return AccessResult.from_role(
                "manage", is_owner=True, is_system=bool(node.is_system)
            )

        if dept_ids is None:
            dept_ids = await cls.get_user_dept_ids(db, user_id)

        by_id = await cls._load_ancestors(db, [node]) if user_id else {node.id: node}
        chain = cls._ancestor_chain_ids(node, by_id) if user_id else [node.id]

        # 祖先文件夹所有者：可管理协作者上传的子项（非直接 owner）
        if cls._owns_ancestor(user_id, chain, by_id):
            if node.is_system:
                return AccessResult(
                    permission="manage",
                    can_view=True,
                    can_edit=False,
                    can_manage=True,
                )
            return AccessResult(
                permission="manage",
                can_view=True,
                can_edit=True,
                can_manage=True,
            )

        role: Optional[str] = None
        if user_id:
            acl_map = await cls._load_acl_map(db, chain, user_id, dept_ids)
            role = cls._acl_role_from_chain(chain, acl_map)

        # is_public 仅作用于节点自身，不沿祖先继承（避免公开文件夹泄露私有子孙）
        if role is None and node.is_public:
            role = "view"

        return AccessResult.from_role(role, is_system=bool(node.is_system))

    @classmethod
    async def batch_resolve(
        cls,
        db: AsyncSession,
        nodes: Sequence[FileManager],
        user_id: Optional[str],
        is_superuser: bool = False,
        dept_ids: Optional[Sequence[str]] = None,
    ) -> Dict[str, AccessResult]:
        if not nodes:
            return {}

        if dept_ids is None and not is_superuser:
            dept_ids = await cls.get_user_dept_ids(db, user_id)

        by_id = await cls._load_ancestors(db, nodes)
        all_chain_ids: Set[str] = set()
        chains: Dict[str, List[str]] = {}
        for node in nodes:
            if not node:
                continue
            chain = cls._ancestor_chain_ids(node, by_id)
            chains[node.id] = chain
            all_chain_ids.update(chain)

        acl_map: Dict[str, str] = {}
        if user_id and not is_superuser:
            acl_map = await cls._load_acl_map(db, all_chain_ids, user_id, dept_ids or [])

        results: Dict[str, AccessResult] = {}
        for node in nodes:
            if not node:
                continue
            if getattr(node, "is_deleted", False) or getattr(node, "deleted_at", None):
                results[node.id] = AccessResult.denied()
                continue
            if is_superuser or (user_id and node.sys_creator_id == user_id):
                results[node.id] = AccessResult.from_role(
                    "manage", is_owner=True, is_system=bool(node.is_system)
                )
                continue

            chain = chains.get(node.id, [node.id])
            if cls._owns_ancestor(user_id, chain, by_id):
                if node.is_system:
                    results[node.id] = AccessResult(
                        permission="manage",
                        can_view=True,
                        can_edit=False,
                        can_manage=True,
                    )
                else:
                    results[node.id] = AccessResult.from_role(
                        "manage", is_system=False
                    )
                continue

            role = cls._acl_role_from_chain(chain, acl_map)
            # is_public 仅节点自身，不继承祖先
            if role is None and node.is_public:
                role = "view"
            results[node.id] = AccessResult.from_role(
                role, is_system=bool(node.is_system)
            )
        return results

    @classmethod
    async def resolve_access_tuple(
        cls,
        db: AsyncSession,
        node: Optional[FileManager],
        user_id: Optional[str],
        is_superuser: bool = False,
        dept_ids: Optional[Sequence[str]] = None,
    ) -> Tuple[bool, bool, bool]:
        """兼容旧 resolve_access 返回值 (can_view, can_edit, can_manage)"""
        result = await cls.resolve(
            db, node, user_id, is_superuser=is_superuser, dept_ids=dept_ids
        )
        return result.can_view, result.can_edit, result.can_manage

    @classmethod
    def _parent_has_acl_or_owner_view(
        cls,
        parent: FileManager,
        user_id: str,
        by_id: Dict[str, FileManager],
        acl_map: Dict[str, str],
    ) -> bool:
        """
        父节点是否因「所有权/ACL」对我可见（不含纯 is_public）。
        用于共享根判定，避免父公开导致 ACL 子项从「与我共享」消失。
        """
        if parent.sys_creator_id == user_id:
            return True
        chain = cls._ancestor_chain_ids(parent, by_id)
        if cls._owns_ancestor(user_id, chain, by_id):
            return True
        return cls._acl_role_from_chain(chain, acl_map) is not None

    @classmethod
    async def get_shared_roots(
        cls,
        db: AsyncSession,
        user_id: str,
        page: int = 1,
        page_size: int = 50,
        dept_ids: Optional[Sequence[str]] = None,
        name: Optional[str] = None,
        type_filter: Optional[str] = None,
        file_kinds: Optional[Sequence[str]] = None,
        sort_by: str = "default",
        sort_order: str = "desc",
    ) -> Tuple[List[FileManager], int]:
        """
        「与我共享」根列表：
        ACL 命中我或我的部门、非我创建，且父节点对我没有 ACL/所有权可见性（或无父）。
        纯 is_public 的父节点不阻止子项成为共享根。
        """
        from core.file_manager.browse_query import (
            filter_items_by_kinds,
            parse_sort,
            sort_items_in_memory,
        )

        if dept_ids is None:
            dept_ids = await cls.get_user_dept_ids(db, user_id)

        acl_result = await db.execute(
            select(FileCollaborator.file_id).where(
                FileCollaborator.is_deleted == False,  # noqa: E712
                cls.subject_match_clause(user_id, dept_ids),
            ).distinct()
        )
        acl_node_ids = [row[0] for row in acl_result.all()]
        if not acl_node_ids:
            return [], 0

        conditions = [
            FileManager.id.in_(acl_node_ids),
            FileManager.is_deleted == False,  # noqa: E712
            FileManager.deleted_at.is_(None),
            or_(
                FileManager.sys_creator_id.is_(None),
                FileManager.sys_creator_id != user_id,
            ),
        ]
        if name:
            conditions.append(FileManager.name.ilike(f"%{name}%"))
        if type_filter:
            conditions.append(FileManager.type == type_filter)

        result = await db.execute(select(FileManager).where(*conditions))
        candidates = list(result.scalars().all())
        if not candidates:
            return [], 0

        parent_ids = {n.parent_id for n in candidates if n.parent_id}
        parents: Dict[str, FileManager] = {}
        if parent_ids:
            p_result = await db.execute(
                select(FileManager).where(
                    FileManager.id.in_(list(parent_ids)),
                    FileManager.is_deleted == False,  # noqa: E712
                )
            )
            parents = {p.id: p for p in p_result.scalars().all()}

        # 加载候选+父节点的祖先链与 ACL（不含 public）
        to_load = list(candidates) + list(parents.values())
        by_id = await cls._load_ancestors(db, to_load)
        all_chain_ids: Set[str] = set()
        for node in to_load:
            all_chain_ids.update(cls._ancestor_chain_ids(node, by_id))
        acl_map = await cls._load_acl_map(db, all_chain_ids, user_id, dept_ids)

        roots: List[FileManager] = []
        for node in candidates:
            if not node.parent_id:
                roots.append(node)
                continue
            parent = parents.get(node.parent_id) or by_id.get(node.parent_id)
            if not parent:
                roots.append(node)
                continue
            if not cls._parent_has_acl_or_owner_view(
                parent, user_id, by_id, acl_map
            ):
                roots.append(node)

        field, order = parse_sort(sort_by, sort_order)
        roots = filter_items_by_kinds(roots, file_kinds)
        # 启用类型筛选时仅保留文件；未筛选时保留文件夹+文件
        roots = sort_items_in_memory(roots, field, order)
        total = len(roots)
        start = max(0, (page - 1) * page_size)
        end = start + page_size
        return roots[start:end], total

    @classmethod
    def my_permission_label(cls, access: Optional[AccessResult]) -> Optional[str]:
        if not access:
            return None
        return access.permission
