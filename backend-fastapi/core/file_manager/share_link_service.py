#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""文件分享链接服务"""
import secrets
from datetime import datetime, timedelta, timezone
from typing import List, Optional, Tuple

from sqlalchemy import case, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from core.file_manager.model import FileManager
from core.file_manager.share_link_model import FileShareLink
from core.file_manager.temp_token_service import FileAccessTokenService
from utils.security import hash_password, verify_password

# unlock 后签发的短期 stream 令牌有效期（秒）
SHARE_ACCESS_TOKEN_TTL = 2 * 3600
# 访客列目录单页上限，防止超大目录一次拉爆
SHARE_CHILDREN_MAX = 500

# expires_in 预设（秒）；0 / None 表示永不过期
EXPIRES_IN_PRESETS = {
    "1d": 86400,
    "7d": 7 * 86400,
    "30d": 30 * 86400,
    "never": None,
}


class ShareLinkError(Exception):
    """分享链接业务错误"""

    def __init__(self, message: str, *, code: str = "SHARE_ERROR", status_code: int = 400):
        super().__init__(message)
        self.code = code
        self.status_code = status_code


def _utcnow_naive() -> datetime:
    return datetime.utcnow()


def _as_naive_utc(value: Optional[datetime]) -> Optional[datetime]:
    """将带时区的 datetime 归一为 naive UTC，便于与库内 utcnow 比较"""
    if value is None:
        return None
    if value.tzinfo is None:
        return value
    return value.astimezone(timezone.utc).replace(tzinfo=None)


class FileShareLinkService:
    """文件分享链接 CRUD 与访客解锁"""

    SHARE_PATH_PREFIX = "/file-share"

    @staticmethod
    def generate_token() -> str:
        return secrets.token_urlsafe(24)

    @staticmethod
    def dt_iso_utc(value: Optional[datetime]) -> Optional[str]:
        """序列化为带 Z 的 UTC ISO，避免前端按本地时区误解析"""
        if value is None:
            return None
        naive = _as_naive_utc(value)
        if naive is None:
            return None
        return naive.isoformat() + "Z"

    @classmethod
    def resolve_expires_at(
        cls,
        *,
        expires_in: Optional[str] = None,
        expires_at: Optional[datetime] = None,
    ) -> Optional[datetime]:
        if expires_at is not None:
            return _as_naive_utc(expires_at)
        if not expires_in or expires_in == "never":
            return None
        if expires_in in EXPIRES_IN_PRESETS:
            seconds = EXPIRES_IN_PRESETS[expires_in]
            if seconds is None:
                return None
            return _utcnow_naive() + timedelta(seconds=seconds)
        # 纯数字秒
        try:
            seconds = int(expires_in)
        except (TypeError, ValueError) as exc:
            raise ShareLinkError("无效的过期时间", code="INVALID_EXPIRES") from exc
        if seconds <= 0:
            return None
        return _utcnow_naive() + timedelta(seconds=seconds)

    @classmethod
    def link_status(cls, link: FileShareLink) -> str:
        if link.revoked or link.is_deleted:
            return "revoked"
        if link.expires_at and _as_naive_utc(link.expires_at) <= _utcnow_naive():
            return "expired"
        if (
            link.max_access_count is not None
            and link.access_count >= link.max_access_count
        ):
            return "exhausted"
        return "active"

    @classmethod
    def assert_usable(cls, link: FileShareLink) -> None:
        status = cls.link_status(link)
        if status == "revoked":
            raise ShareLinkError("分享链接已撤销", code="REVOKED", status_code=410)
        if status == "expired":
            raise ShareLinkError("分享链接已过期", code="EXPIRED", status_code=410)
        if status == "exhausted":
            raise ShareLinkError(
                "分享链接访问次数已用尽", code="EXHAUSTED", status_code=410
            )

    @classmethod
    def assert_token_still_valid(cls, link: Optional[FileShareLink]) -> None:
        """已签发的 stream 令牌复查：撤销/过期立即失效；次数用尽不影响已拿到的令牌"""
        if not link or link.is_deleted:
            raise ShareLinkError("分享链接不存在", code="NOT_FOUND", status_code=404)
        if link.revoked:
            raise ShareLinkError("分享链接已撤销", code="REVOKED", status_code=410)
        if link.expires_at and _as_naive_utc(link.expires_at) <= _utcnow_naive():
            raise ShareLinkError("分享链接已过期", code="EXPIRED", status_code=410)

    @classmethod
    def to_manage_dict(cls, link: FileShareLink) -> dict:
        return {
            "id": link.id,
            "token": link.token,
            "fileId": link.file_id,
            "sharePath": f"{cls.SHARE_PATH_PREFIX}/{link.token}",
            "hasPassword": bool(link.password_hash),
            "expiresAt": cls.dt_iso_utc(link.expires_at),
            "maxAccessCount": link.max_access_count,
            "accessCount": link.access_count or 0,
            "revoked": bool(link.revoked),
            "status": cls.link_status(link),
            "createdBy": link.created_by,
            "createdAt": cls.dt_iso_utc(link.sys_create_datetime),
        }

    @classmethod
    async def list_by_file(
        cls,
        db: AsyncSession,
        file_id: str,
    ) -> List[FileShareLink]:
        result = await db.execute(
            select(FileShareLink)
            .where(
                FileShareLink.file_id == file_id,
                FileShareLink.is_deleted == False,  # noqa: E712
            )
            .order_by(FileShareLink.sys_create_datetime.desc())
        )
        return list(result.scalars().all())

    @classmethod
    async def is_under_share_root(
        cls,
        db: AsyncSession,
        root: FileManager,
        item: FileManager,
    ) -> bool:
        """判断 item 是否为分享根或其子孙。

        必须沿 parent_id 上溯，不能仅用 path 前缀：不同用户可拥有相同 path 字符串，
        否则会出现跨用户越权访问。
        """
        if not root or not item:
            return False
        if item.id == root.id:
            return True

        from core.file_manager.service import FileManagerService

        cursor_id = item.parent_id
        seen = {item.id}
        # 防御异常环 / 过深目录
        for _ in range(256):
            if not cursor_id:
                return False
            if cursor_id == root.id:
                return True
            if cursor_id in seen:
                return False
            seen.add(cursor_id)
            parent = await FileManagerService.get_by_id(db, cursor_id)
            if not parent:
                return False
            cursor_id = parent.parent_id
        return False

    @classmethod
    def _assert_shareable_target(cls, file_obj: FileManager) -> None:
        if file_obj.type not in ("file", "folder"):
            raise ShareLinkError("不支持的资源类型", code="INVALID_TYPE")
        if getattr(file_obj, "is_system", False):
            raise ShareLinkError("系统文件夹不支持分享", code="SYSTEM_FOLDER")
        if getattr(file_obj, "deleted_at", None) or file_obj.is_deleted:
            raise ShareLinkError(
                "资源已在回收站" if file_obj.type == "folder" else "文件已在回收站",
                code="IN_TRASH",
            )

    @classmethod
    async def create(
        cls,
        db: AsyncSession,
        *,
        file_obj: FileManager,
        created_by: Optional[str],
        password: Optional[str] = None,
        expires_in: Optional[str] = None,
        expires_at: Optional[datetime] = None,
        max_access_count: Optional[int] = None,
    ) -> FileShareLink:
        cls._assert_shareable_target(file_obj)

        if max_access_count is not None and max_access_count < 1:
            raise ShareLinkError("访问次数上限无效", code="INVALID_MAX_ACCESS")

        resolved_expires = cls.resolve_expires_at(
            expires_in=expires_in, expires_at=expires_at
        )
        if resolved_expires and resolved_expires <= _utcnow_naive():
            raise ShareLinkError("过期时间必须晚于当前时间", code="INVALID_EXPIRES")

        password_hash = None
        if password is not None and str(password).strip():
            password_hash = hash_password(str(password).strip())

        link = FileShareLink(
            token=cls.generate_token(),
            file_id=file_obj.id,
            password_hash=password_hash,
            expires_at=resolved_expires,
            max_access_count=max_access_count,
            access_count=0,
            revoked=False,
            created_by=created_by,
            sys_creator_id=created_by,
            sys_modifier_id=created_by,
        )
        db.add(link)
        await db.commit()
        await db.refresh(link)
        return link

    @classmethod
    async def revoke_for_files(
        cls,
        db: AsyncSession,
        file_ids: List[str],
        *,
        commit: bool = True,
    ) -> int:
        """批量撤销若干文件上的有效分享链接（软删/进回收站时调用）"""
        ids = [fid for fid in dict.fromkeys(file_ids or []) if fid]
        if not ids:
            return 0
        links: List[FileShareLink] = []
        # 分批 IN，避免超大文件夹一次 SQL 过长
        chunk_size = 500
        for i in range(0, len(ids), chunk_size):
            chunk = ids[i : i + chunk_size]
            result = await db.execute(
                select(FileShareLink).where(
                    FileShareLink.file_id.in_(chunk),
                    FileShareLink.is_deleted == False,  # noqa: E712
                    FileShareLink.revoked == False,  # noqa: E712
                )
            )
            links.extend(result.scalars().all())
        count = 0
        for link in links:
            link.revoked = True
            await FileAccessTokenService.revoke_share_link_tokens(
                db, link.id, commit=False
            )
            count += 1
        if commit and count:
            await db.commit()
        return count

    @classmethod
    async def revoke(
        cls,
        db: AsyncSession,
        *,
        file_id: str,
        link_id: str,
    ) -> FileShareLink:
        result = await db.execute(
            select(FileShareLink).where(
                FileShareLink.id == link_id,
                FileShareLink.file_id == file_id,
                FileShareLink.is_deleted == False,  # noqa: E712
            )
        )
        link = result.scalar_one_or_none()
        if not link:
            raise ShareLinkError("分享链接不存在", code="NOT_FOUND", status_code=404)
        link.revoked = True
        await FileAccessTokenService.revoke_share_link_tokens(
            db, link.id, commit=False
        )
        await db.commit()
        await db.refresh(link)
        return link

    @classmethod
    async def get_by_token(
        cls,
        db: AsyncSession,
        token: str,
        *,
        for_update: bool = False,
    ) -> Optional[FileShareLink]:
        stmt = select(FileShareLink).where(
            FileShareLink.token == token,
            FileShareLink.is_deleted == False,  # noqa: E712
        )
        if for_update:
            # 必须 populate_existing，否则会话缓存可能导致读到陈旧 access_count
            stmt = stmt.with_for_update().execution_options(populate_existing=True)
        result = await db.execute(stmt)
        return result.scalar_one_or_none()

    @classmethod
    async def get_by_id(
        cls,
        db: AsyncSession,
        link_id: str,
    ) -> Optional[FileShareLink]:
        result = await db.execute(
            select(FileShareLink).where(
                FileShareLink.id == link_id,
                FileShareLink.is_deleted == False,  # noqa: E712
            )
        )
        return result.scalar_one_or_none()

    @classmethod
    async def _load_share_root(
        cls,
        db: AsyncSession,
        link: FileShareLink,
    ) -> FileManager:
        from core.file_manager.service import FileManagerService

        file_obj = await FileManagerService.get_by_id(db, link.file_id)
        if (
            not file_obj
            or file_obj.type not in ("file", "folder")
            or getattr(file_obj, "deleted_at", None)
            or file_obj.is_deleted
        ):
            raise ShareLinkError("分享内容不存在或已删除", code="FILE_GONE", status_code=410)
        return file_obj

    @classmethod
    async def get_meta(
        cls,
        db: AsyncSession,
        token: str,
    ) -> Tuple[FileShareLink, FileManager]:
        link = await cls.get_by_token(db, token)
        if not link:
            raise ShareLinkError("分享链接不存在", code="NOT_FOUND", status_code=404)
        cls.assert_usable(link)
        file_obj = await cls._load_share_root(db, link)
        return link, file_obj

    @classmethod
    async def unlock(
        cls,
        db: AsyncSession,
        token: str,
        *,
        password: Optional[str] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> Tuple[FileShareLink, FileManager, object]:
        # 先无锁校验（含提取码），避免错误密码长时间占行锁
        link = await cls.get_by_token(db, token)
        if not link:
            raise ShareLinkError("分享链接不存在", code="NOT_FOUND", status_code=404)
        cls.assert_usable(link)

        file_obj = await cls._load_share_root(db, link)

        if link.password_hash:
            if not password or not str(password).strip():
                raise ShareLinkError("请输入提取码", code="PASSWORD_REQUIRED", status_code=401)
            if not verify_password(str(password).strip(), link.password_hash):
                raise ShareLinkError("提取码错误", code="PASSWORD_WRONG", status_code=401)

        # 行锁后再次校验次数/状态，避免并发冲破上限
        link = await cls.get_by_token(db, token, for_update=True)
        if not link:
            raise ShareLinkError("分享链接不存在", code="NOT_FOUND", status_code=404)
        cls.assert_usable(link)
        # 锁后再取根资源，避免解锁瞬间被删仍签发令牌
        file_obj = await cls._load_share_root(db, link)

        link.access_count = (link.access_count or 0) + 1
        access_token = await FileAccessTokenService.create_token(
            db=db,
            file_id=file_obj.id,
            expires_in_seconds=SHARE_ACCESS_TOKEN_TTL,
            ip_address=ip_address,
            user_agent=user_agent,
            purpose="share",
            share_link_id=link.id,
            commit=False,
        )
        await db.commit()
        await db.refresh(link)
        await db.refresh(access_token)
        return link, file_obj, access_token

    @classmethod
    async def resolve_share_session(
        cls,
        db: AsyncSession,
        token: str,
        access_token: str,
    ) -> Tuple[FileShareLink, FileManager, object]:
        """校验分享外链 + 已签发的临时访问令牌，返回 (link, root, token_obj)"""
        link = await cls.get_by_token(db, token)
        if not link:
            raise ShareLinkError("分享链接不存在", code="NOT_FOUND", status_code=404)
        cls.assert_token_still_valid(link)

        token_obj = await FileAccessTokenService.verify_token(db, access_token)
        if not token_obj:
            raise ShareLinkError("访问令牌无效或已过期", code="TOKEN_INVALID", status_code=401)
        purpose = (getattr(token_obj, "purpose", None) or "stream").lower()
        if purpose != "share":
            raise ShareLinkError("令牌用途不匹配", code="TOKEN_MISMATCH", status_code=403)
        if getattr(token_obj, "share_link_id", None) != link.id:
            raise ShareLinkError("令牌与分享不匹配", code="TOKEN_MISMATCH", status_code=403)
        if token_obj.file_id != link.file_id:
            raise ShareLinkError("令牌与分享不匹配", code="TOKEN_MISMATCH", status_code=403)

        root = await cls._load_share_root(db, link)
        return link, root, token_obj

    @classmethod
    async def list_children(
        cls,
        db: AsyncSession,
        token: str,
        *,
        access_token: str,
        parent_id: Optional[str] = None,
    ) -> dict:
        """访客浏览分享文件夹下的直接子项（含面包屑）"""
        _link, root, _token_obj = await cls.resolve_share_session(
            db, token, access_token
        )
        if root.type != "folder":
            raise ShareLinkError("该分享不是文件夹", code="NOT_FOLDER", status_code=400)

        from core.file_manager.service import FileManagerService

        folder_id = parent_id or root.id
        folder = await FileManagerService.get_by_id(db, folder_id)
        if (
            not folder
            or folder.type != "folder"
            or getattr(folder, "deleted_at", None)
            or folder.is_deleted
            or not await cls.is_under_share_root(db, root, folder)
        ):
            raise ShareLinkError("目录不存在或不在分享范围内", code="FOLDER_GONE", status_code=404)

        base_filter = (
            FileManager.parent_id == folder.id,
            FileManager.is_deleted == False,  # noqa: E712
        )
        total_result = await db.execute(
            select(func.count(FileManager.id)).where(*base_filter)
        )
        total = int(total_result.scalar() or 0)

        result = await db.execute(
            select(FileManager)
            .where(*base_filter)
            .order_by(
                case((FileManager.type == "folder", 0), else_=1),
                FileManager.name.asc(),
            )
            .limit(SHARE_CHILDREN_MAX)
        )
        children = list(result.scalars().all())

        # 面包屑：从当前目录向上走到分享根；若链断裂未命中根则只保留已校验节点
        crumbs = []
        cursor: Optional[FileManager] = folder
        seen = set()
        hit_root = False
        while cursor and cursor.id not in seen:
            seen.add(cursor.id)
            crumbs.append(
                {
                    "id": cursor.id,
                    "name": cursor.name,
                    "isRoot": cursor.id == root.id,
                }
            )
            if cursor.id == root.id:
                hit_root = True
                break
            if not cursor.parent_id:
                break
            parent = await FileManagerService.get_by_id(db, cursor.parent_id)
            if not parent:
                break
            cursor = parent
        if not hit_root:
            # 数据异常时不暴露分享根之外的路径
            crumbs = [
                {"id": root.id, "name": root.name, "isRoot": True},
                {"id": folder.id, "name": folder.name, "isRoot": False},
            ] if folder.id != root.id else [
                {"id": root.id, "name": root.name, "isRoot": True}
            ]
        else:
            crumbs.reverse()

        items = []
        for child in children:
            items.append(
                {
                    "id": child.id,
                    "name": child.name,
                    "type": child.type,
                    "fileExt": child.file_ext,
                    "mimeType": child.mime_type,
                    "fileSize": child.size or 0,
                    "updatedAt": cls.dt_iso_utc(
                        getattr(child, "sys_update_datetime", None)
                        or getattr(child, "sys_create_datetime", None)
                    ),
                }
            )

        return {
            "rootId": root.id,
            "rootName": root.name,
            "parentId": folder.id,
            "breadcrumb": crumbs,
            "items": items,
            "total": total,
            "truncated": total > len(items),
        }
