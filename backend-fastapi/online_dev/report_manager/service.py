#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
报表设计器服务（异步版本）

与 page_manager 同构：报表元数据 CRUD + 设计版本管理 + 发布到菜单 + 导入导出。

版本状态机（与前端 i18n 语义一致）：
    0 设计中  —— 可自由编辑，保存写入这里
    1 启用中  —— 已发布，运行时读取这个版本，不可编辑、不可删除
    2 已归档  —— 被新发布版本取代，仅作历史留档

发布动作 = 把当前设计版本(0) 置为启用(1)，原启用版本(1) 归档为(2)，
并自动复制一份新的设计版本(0) 供后续修改。
"""
import logging
from typing import Any, Dict, List, Optional

from sqlalchemy import and_, delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.data_scope_utils import apply_data_scope_to_conditions, get_data_scope_filter
from app.db_dialect import coerce_json_column_value
from online_dev.report_manager.model import (
    ReportDataset,
    ReportTemplate,
    ReportVersion,
)

logger = logging.getLogger(__name__)

# 资源类型（用于数据权限配置）
RESOURCE_TYPE = "report"
RESOURCE_DISPLAY_NAME = "报表管理"

# 版本状态
STATE_DRAFT = 0
STATE_ACTIVE = 1
STATE_ARCHIVED = 2

# 模板状态
STATUS_DRAFT = "draft"
STATUS_PUBLISHED = "published"

# 发布后的菜单路由前缀（core/application/import_export.py 已按此前缀重映射编码）
MENU_PATH_PREFIX = "/report-render/"
MENU_COMPONENT = "online-dev/report-render/index"
DEFAULT_MENU_ICON = "lucide:file-spreadsheet"


class ReportServiceException(Exception):
    """报表服务异常"""
    pass


# ============ 字段归一化 ============

def _pick(data: Dict[str, Any], *keys: str, default: Any = None) -> Any:
    """按给定顺序取第一个存在且非 None 的键，兼容 camelCase / snake_case 两种入参。"""
    for key in keys:
        if key in data and data[key] is not None:
            return data[key]
    return default


def normalize_status(value: Any) -> str:
    normalized = str(value or STATUS_DRAFT).strip().lower()
    if normalized not in (STATUS_DRAFT, STATUS_PUBLISHED):
        return STATUS_DRAFT
    return normalized


def _json_dict(value: Any) -> Dict[str, Any]:
    """JSON 列可能是 dict / str / None，统一成 dict。"""
    coerced = coerce_json_column_value(value, {})
    return coerced if isinstance(coerced, dict) else {}


def _json_list(value: Any) -> List[Any]:
    coerced = coerce_json_column_value(value, [])
    return coerced if isinstance(coerced, list) else []


def _json_any(value: Any, default: Any = None) -> Any:
    """原样保留 list / dict（转换配置两种形态都合法）。"""
    coerced = coerce_json_column_value(value, default)
    if isinstance(coerced, (list, dict)):
        return coerced
    return default if default is not None else []


def normalize_datasets(raw: Any) -> List[Dict[str, Any]]:
    """
    归一化数据集入参。

    设计器上送的是 dataSetList，元素形如
    {dataSourceId, alias, fieldMapping, convertConfig, sort}；
    导入文件里可能是 snake_case，且可能只带 dataSourceCode，两种都接。
    """
    if not raw:
        return []
    if not isinstance(raw, list):
        return []

    result: List[Dict[str, Any]] = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        data_source_code = _pick(item, "dataSourceCode", "data_source_code", "sourceCode")
        alias = _pick(item, "alias", "name")
        result.append({
            "id": _pick(item, "id"),
            # 前端本地新建数据集时 alias 缺省会回落到数据源编码
            "alias": (alias or data_source_code or "").strip(),
            "data_source_id": _pick(item, "dataSourceId", "data_source_id"),
            "data_source_code": data_source_code,
            "field_mapping": _pick(item, "fieldMapping", "field_mapping", default={}),
            "convert_config": _pick(item, "convertConfig", "convert_config", default={}),
            "sort": item.get("sort"),
        })
    return result


def serialize_datasets(
        datasets: List[ReportDataset],
        data_source_map: Optional[Dict[str, Dict[str, str]]] = None,
) -> List[Dict[str, Any]]:
    """
    数据集出参（snake_case，与 GET /version/{id} 的契约一致）。

    data_source_map 用于补出 data_source_code / data_source_name，
    前端数据集面板显示名称、导入时按编码匹配都要用。
    """
    data_source_map = data_source_map or {}
    output = []
    for item in datasets:
        extra = data_source_map.get(str(item.data_source_id), {})
        output.append({
            "id": str(item.id),
            "alias": item.alias or "",
            "data_source_id": item.data_source_id,
            "data_source_code": extra.get("code", ""),
            "data_source_name": extra.get("name", ""),
            "field_mapping": _json_dict(item.field_mapping),
            "convert_config": _json_dict(item.convert_config),
            "sort": item.sort or 0,
        })
    return output


# ============ 版本内容归一化 ============

_VERSION_CONTENT_KEYS = (
    ("snapshot", ("snapshot",)),
    ("cells", ("cells",)),
    ("query_list", ("queryList", "query_list")),
    ("sort_list", ("sortList", "sort_list")),
    ("column_list", ("columnList", "column_list")),
    ("fence_list", ("fenceList", "fence_list")),
    ("convert_config", ("convertConfig", "convert_config")),
)


def extract_version_content(data: Dict[str, Any]) -> Dict[str, Any]:
    """从入参里抽出属于版本的字段（snapshot/cells/各面板配置）。"""
    content: Dict[str, Any] = {}
    for column, keys in _VERSION_CONTENT_KEYS:
        if any(key in data for key in keys):
            value = _pick(data, *keys)
            content[column] = value if value is not None else None
    return content


def serialize_version_content(version: Optional[ReportVersion], camel: bool = False) -> Dict[str, Any]:
    """
    版本内容出参。

    默认 snake_case（GET /version/{id} 的契约就是 snake_case）。
    camel=True 时给内部调用方用不着，保留开关只为兼容调试。
    """
    if version is None:
        return {}

    content = {
        "snapshot": _json_dict(version.snapshot),
        # cells 是"单元格自定义属性表"，前端按对象用（j.cells||{}），不能当数组
        "cells": _json_dict(version.cells),
        "query_list": _json_list(version.query_list),
        "sort_list": _json_list(version.sort_list),
        "column_list": _json_list(version.column_list),
        "fence_list": _json_list(version.fence_list),
        # convert_config 允许 array 或 {list:[...]} 两种形态
        "convert_config": _json_any(version.convert_config, []),
    }
    if camel:
        return {
            "versionId": str(version.id),
            "version": version.version,
            "state": version.state,
            "snapshot": content["snapshot"],
            "cells": content["cells"],
            "queryList": content["query_list"],
            "sortList": content["sort_list"],
            "columnList": content["column_list"],
            "fenceList": content["fence_list"],
            "convertConfig": content["convert_config"],
        }

    return {
        "id": str(version.id),
        "version": version.version,
        "state": version.state,
        "sys_create_datetime": None,  # 由调用方按需填充
        "sys_update_datetime": None,
        **content,
    }


async def load_data_source_map(db: AsyncSession, datasets: List[ReportDataset]) -> Dict[str, Dict[str, str]]:
    """批量取数据源编码/名称，供数据集出参补字段。"""
    from core.data_source.model import DataSource

    ids = {str(item.data_source_id) for item in datasets if item.data_source_id}
    if not ids:
        return {}

    rows = await db.execute(
        select(DataSource.id, DataSource.code, DataSource.name).where(DataSource.id.in_(ids))
    )
    return {str(row.id): {"code": row.code, "name": row.name} for row in rows}


class ReportService:
    """
    报表元数据与版本管理服务

    数据权限：使用 list_with_data_scope() 自动应用数据权限。
    """

    # ============ 查询 ============

    @staticmethod
    def _scope_conditions() -> List[Any]:
        conditions = [ReportTemplate.is_deleted == False]  # noqa: E712
        return conditions

    @staticmethod
    async def list(
            db: AsyncSession,
            page: int = 1,
            page_size: int = 20,
            application_id: str = None,
            name: str = None,
            code: str = None,
            category: str = None,
            status: str = None,
    ) -> Dict[str, Any]:
        """分页查询报表列表"""
        conditions = ReportService._scope_conditions()

        if application_id:
            conditions.append(ReportTemplate.application_id == application_id)
        else:
            conditions.append(ReportTemplate.application_id.is_(None))

        if name:
            conditions.append(ReportTemplate.name.ilike(f"%{name}%"))
        if code:
            conditions.append(ReportTemplate.code.ilike(f"%{code}%"))
        if category:
            conditions.append(ReportTemplate.category == category)
        if status:
            conditions.append(ReportTemplate.status == status)

        count_stmt = select(func.count(ReportTemplate.id)).where(and_(*conditions))
        total = (await db.execute(count_stmt)).scalar() or 0

        offset = (page - 1) * page_size
        stmt = (
            select(ReportTemplate)
            .where(and_(*conditions))
            .order_by(ReportTemplate.sort, ReportTemplate.sys_create_datetime.desc())
            .offset(offset)
            .limit(page_size)
        )
        items = list((await db.execute(stmt)).scalars().all())
        return {"items": items, "total": total, "page": page, "page_size": page_size}

    @staticmethod
    async def list_with_data_scope(
            db: AsyncSession,
            page: int = 1,
            page_size: int = 20,
            application_id: str = None,
            name: str = None,
            code: str = None,
            category: str = None,
            status: str = None,
    ) -> Dict[str, Any]:
        """分页查询报表列表（带数据权限过滤）"""
        conditions = ReportService._scope_conditions()

        if application_id:
            conditions.append(ReportTemplate.application_id == application_id)
        else:
            conditions.append(ReportTemplate.application_id.is_(None))

        if name:
            conditions.append(ReportTemplate.name.ilike(f"%{name}%"))
        if code:
            conditions.append(ReportTemplate.code.ilike(f"%{code}%"))
        if category:
            conditions.append(ReportTemplate.category == category)
        if status:
            conditions.append(ReportTemplate.status == status)

        data_scope_filter = await get_data_scope_filter(db, RESOURCE_TYPE)
        conditions.extend(apply_data_scope_to_conditions(ReportTemplate, data_scope_filter))

        count_stmt = select(func.count(ReportTemplate.id)).where(and_(*conditions))
        total = (await db.execute(count_stmt)).scalar() or 0

        offset = (page - 1) * page_size
        stmt = (
            select(ReportTemplate)
            .where(and_(*conditions))
            .order_by(ReportTemplate.sort, ReportTemplate.sys_create_datetime.desc())
            .offset(offset)
            .limit(page_size)
        )
        items = list((await db.execute(stmt)).scalars().all())
        return {"items": items, "total": total, "page": page, "page_size": page_size}

    @staticmethod
    async def get(db: AsyncSession, report_id: str) -> ReportTemplate:
        stmt = select(ReportTemplate).where(
            ReportTemplate.id == report_id,
            ReportTemplate.is_deleted == False,  # noqa: E712
        )
        report = (await db.execute(stmt)).scalar_one_or_none()
        if not report:
            raise ReportServiceException(f"报表不存在: {report_id}")
        return report

    @staticmethod
    async def get_by_code(db: AsyncSession, code: str) -> ReportTemplate:
        stmt = select(ReportTemplate).where(
            ReportTemplate.code == code,
            ReportTemplate.is_deleted == False,  # noqa: E712
        )
        report = (await db.execute(stmt)).scalar_one_or_none()
        if not report:
            raise ReportServiceException(f"报表不存在: {code}")
        return report

    # ============ 版本 ============

    @staticmethod
    async def list_versions(db: AsyncSession, report_id: str) -> List[ReportVersion]:
        await ReportService.get(db, report_id)
        stmt = (
            select(ReportVersion)
            .where(
                ReportVersion.template_id == report_id,
                ReportVersion.is_deleted == False,  # noqa: E712
            )
            .order_by(ReportVersion.version.desc())
        )
        return list((await db.execute(stmt)).scalars().all())

    @staticmethod
    async def get_version(db: AsyncSession, version_id: str) -> ReportVersion:
        stmt = select(ReportVersion).where(
            ReportVersion.id == version_id,
            ReportVersion.is_deleted == False,  # noqa: E712
        )
        version = (await db.execute(stmt)).scalar_one_or_none()
        if not version:
            raise ReportServiceException(f"报表版本不存在: {version_id}")
        return version

    @staticmethod
    async def get_design_version(db: AsyncSession, report_id: str) -> ReportVersion:
        """取当前设计版本（state=0）；没有则新建。"""
        stmt = (
            select(ReportVersion)
            .where(
                ReportVersion.template_id == report_id,
                ReportVersion.state == STATE_DRAFT,
                ReportVersion.is_deleted == False,  # noqa: E712
            )
            .order_by(ReportVersion.version.desc())
            .limit(1)
        )
        version = (await db.execute(stmt)).scalar_one_or_none()
        if version:
            return version
        return await ReportService._create_version(db, report_id, state=STATE_DRAFT)

    @staticmethod
    async def get_active_version(db: AsyncSession, report_id: str) -> Optional[ReportVersion]:
        """取启用中的版本（state=1），即运行时真正读的那个。"""
        stmt = (
            select(ReportVersion)
            .where(
                ReportVersion.template_id == report_id,
                ReportVersion.state == STATE_ACTIVE,
                ReportVersion.is_deleted == False,  # noqa: E712
            )
            .order_by(ReportVersion.version.desc())
            .limit(1)
        )
        return (await db.execute(stmt)).scalar_one_or_none()

    @staticmethod
    async def _next_version_no(db: AsyncSession, report_id: str) -> int:
        stmt = select(func.max(ReportVersion.version)).where(
            ReportVersion.template_id == report_id
        )
        current = (await db.execute(stmt)).scalar()
        return int(current or 0) + 1

    @staticmethod
    async def _create_version(
            db: AsyncSession,
            report_id: str,
            state: int = STATE_DRAFT,
            source: Optional[ReportVersion] = None,
            user_id: str = None,
    ) -> ReportVersion:
        version = ReportVersion(
            template_id=report_id,
            version=await ReportService._next_version_no(db, report_id),
            state=state,
            snapshot=_json_dict(source.snapshot) if source else {},
            cells=_json_dict(source.cells) if source else {},
            query_list=_json_list(source.query_list) if source else [],
            sort_list=_json_list(source.sort_list) if source else [],
            column_list=_json_list(source.column_list) if source else [],
            fence_list=_json_list(source.fence_list) if source else [],
            convert_config=_json_any(source.convert_config, []) if source else [],
            sys_creator_id=user_id,
            sys_modifier_id=user_id,
        )
        db.add(version)
        await db.flush()
        return version

    @staticmethod
    async def list_datasets(db: AsyncSession, version_id: str) -> List[ReportDataset]:
        stmt = (
            select(ReportDataset)
            .where(
                ReportDataset.version_id == version_id,
                ReportDataset.is_deleted == False,  # noqa: E712
            )
            .order_by(ReportDataset.sort, ReportDataset.sys_create_datetime)
        )
        return list((await db.execute(stmt)).scalars().all())

    # ============ 数据集落库 ============

    @staticmethod
    async def _resolve_data_source_id(db: AsyncSession, item: Dict[str, Any]) -> Optional[str]:
        """数据集指向的数据源：给了 ID 用它，只给编码则按编码查。"""
        data_source_id = item.get("data_source_id")
        if data_source_id:
            return str(data_source_id)

        code = item.get("data_source_code")
        if not code:
            return None

        from core.data_source.model import DataSource

        stmt = select(DataSource.id).where(
            DataSource.code == code,
            DataSource.is_deleted == False,  # noqa: E712
        )
        found = (await db.execute(stmt)).scalar_one_or_none()
        if not found:
            raise ReportServiceException(f"数据集引用的数据源不存在: {code}")
        return str(found)

    @staticmethod
    async def _replace_datasets(
            db: AsyncSession,
            version_id: str,
            datasets: List[Dict[str, Any]],
            user_id: str = None,
    ) -> None:
        """整体替换某版本的数据集（设计器保存时整表重写，避免逐条 diff）。"""
        await db.execute(
            delete(ReportDataset).where(ReportDataset.version_id == version_id)
        )
        for index, item in enumerate(datasets or []):
            alias = (item.get("alias") or "").strip()
            if not alias:
                raise ReportServiceException("数据集别名不能为空")
            data_source_id = await ReportService._resolve_data_source_id(db, item)
            if not data_source_id:
                raise ReportServiceException(f"数据集「{alias}」未选择数据源")

            sort_value = item.get("sort")
            db.add(ReportDataset(
                version_id=version_id,
                data_source_id=data_source_id,
                alias=alias,
                field_mapping=item.get("field_mapping") or {},
                convert_config=item.get("convert_config") or {},
                sort=sort_value if isinstance(sort_value, int) else index,
                sys_creator_id=user_id,
                sys_modifier_id=user_id,
            ))
        await db.flush()

    # ============ 创建 / 更新 ============

    @staticmethod
    async def create(
            db: AsyncSession,
            data: Dict[str, Any],
            user_id: str = None,
    ) -> ReportTemplate:
        """创建报表：元数据 + 首个设计版本 + 数据集"""
        code = (data.get("code") or "").strip()
        if not code:
            raise ReportServiceException("报表编码不能为空")

        stmt = select(ReportTemplate).where(
            ReportTemplate.code == code,
            ReportTemplate.is_deleted == False,  # noqa: E712
        )
        if (await db.execute(stmt)).scalar_one_or_none():
            raise ReportServiceException(f"报表编码已存在: {code}")

        from utils.context import get_current_user_info_from_context

        user_info = get_current_user_info_from_context() or {}
        actor_id = user_id or user_info.get("user_id")

        report = ReportTemplate(
            application_id=data.get("application_id"),
            name=data.get("name") or code,
            code=code,
            category=data.get("category") or "",
            description=data.get("description") or "",
            status=STATUS_DRAFT,
            allow_export=bool(data.get("allow_export", True)),
            allow_print=bool(data.get("allow_print", True)),
            allow_watermark=bool(data.get("allow_watermark", False)),
            watermark_config=data.get("watermark_config") or {},
            sort=data.get("sort", 0),
            sys_creator_id=actor_id,
            sys_modifier_id=actor_id,
        )
        if user_info.get("dept_id"):
            report.sys_dept_id = user_info.get("dept_id")

        db.add(report)
        await db.flush()

        version = await ReportService._create_version(db, str(report.id), state=STATE_DRAFT, user_id=actor_id)

        content = extract_version_content(data)
        for column, value in content.items():
            setattr(version, column, value)
        await ReportService._replace_datasets(
            db, str(version.id), normalize_datasets(data.get("datasets")), actor_id
        )

        await db.commit()
        await db.refresh(report)
        logger.info("报表创建成功: %s", report.code)
        return report

    @staticmethod
    async def update(
            db: AsyncSession,
            report_id: str,
            data: Dict[str, Any],
            user_id: str = None,
    ) -> ReportTemplate:
        """更新报表元数据与设置（不动版本内容）"""
        report = await ReportService.get(db, report_id)

        if "name" in data and data["name"] is not None:
            report.name = data["name"]
        if "category" in data and data["category"] is not None:
            report.category = data["category"]
        if "description" in data and data["description"] is not None:
            report.description = data["description"]
        if "sort" in data and data["sort"] is not None:
            report.sort = data["sort"]

        for column, keys in (("allow_export", "allowExport"), ("allow_print", "allowPrint"),
                             ("allow_watermark", "allowWatermark")):
            # model_dump() 出来的是 snake_case，手写调用可能是 camelCase，两种都认
            for key in (column, keys):
                if key in data and data[key] is not None:
                    setattr(report, column, bool(data[key]))
                    break

        watermark = _pick(data, "watermark_config", "watermarkConfig")
        if watermark is not None:
            report.watermark_config = watermark

        report.sys_modifier_id = user_id
        await db.commit()
        await db.refresh(report)
        logger.info("报表更新成功: %s", report.code)
        return report

    # ============ 保存设计 ============

    @staticmethod
    async def save_design(
            db: AsyncSession,
            data: Dict[str, Any],
            user_id: str = None,
    ) -> Dict[str, Any]:
        """
        设计器保存（POST /report/save）。

        契约（逆向自前端构建产物）：
            入参 {id: templateId, versionId, snapshot, cells, queryList, sortList,
                  columnList, fenceList, convertConfig, dataSetList, type}
            type=0  就地保存当前设计版本
            type=1  保存后把该版本置为启用，并另建一个设计版本（前端文案：
                    "发布成功，已创建新的设计版本"）
            出参 {version_id}
        """
        # 注意：这里的 id 是 templateId（报表 id），不是版本 id
        report_id = _pick(data, "id", "reportId", "templateId")
        code = _pick(data, "code", "reportCode")

        if report_id:
            report = await ReportService.get(db, str(report_id))
        elif code:
            report = await ReportService.get_by_code(db, code)
        else:
            raise ReportServiceException("缺少报表标识（id 或 code）")

        version_id = _pick(data, "versionId")
        if version_id:
            version = await ReportService.get_version(db, str(version_id))
            if version.template_id != str(report.id):
                raise ReportServiceException("版本不属于该报表")
        else:
            version = await ReportService.get_design_version(db, str(report.id))

        content = extract_version_content(data)
        for column, value in content.items():
            setattr(version, column, value)
        version.sys_modifier_id = user_id

        dataset_payload = _pick(data, "dataSetList", "datasets")
        if dataset_payload is not None:
            await ReportService._replace_datasets(
                db, str(version.id), normalize_datasets(dataset_payload), user_id
            )

        await db.flush()

        save_type = _pick(data, "type", default=0)
        try:
            save_type = int(save_type)
        except (TypeError, ValueError):
            save_type = 0

        result_version_id = str(version.id)

        if save_type == 1:
            # 发布版本：当前版本转启用，其它启用版本归档，再另起一个设计版本
            await db.execute(
                update(ReportVersion)
                .where(
                    ReportVersion.template_id == str(report.id),
                    ReportVersion.state == STATE_ACTIVE,
                    ReportVersion.id != str(version.id),
                )
                .values(state=STATE_ARCHIVED)
            )
            version.state = STATE_ACTIVE
            await db.flush()

            draft = await ReportService._create_version(
                db, str(report.id), state=STATE_DRAFT, source=version, user_id=user_id
            )
            for dataset in await ReportService.list_datasets(db, str(version.id)):
                db.add(ReportDataset(
                    version_id=str(draft.id),
                    data_source_id=dataset.data_source_id,
                    alias=dataset.alias,
                    field_mapping=_json_dict(dataset.field_mapping),
                    convert_config=_json_dict(dataset.convert_config),
                    sort=dataset.sort,
                    sys_creator_id=user_id,
                    sys_modifier_id=user_id,
                ))
            result_version_id = str(draft.id)

        await db.commit()
        logger.info(
            "报表保存成功: %s, version=%s, type=%s", report.code, version.version, save_type
        )
        return {"version_id": result_version_id}

    # ============ 删除 ============

    @staticmethod
    async def _cleanup_report_publish_resources(db: AsyncSession, report: ReportTemplate) -> None:
        """删除发布产生的菜单（取消发布、删除时共用）"""
        from core.menu.model import Menu

        result = await db.execute(
            delete(Menu).where(Menu.path == f"{MENU_PATH_PREFIX}{report.code}")
        )
        if result.rowcount > 0:
            logger.info("物理删除报表菜单: %s, 删除数量: %s", report.code, result.rowcount)

    @staticmethod
    async def delete(db: AsyncSession, report_id: str) -> bool:
        """删除报表（软删除模板、版本与数据集）"""
        from core.menu.service import MenuService

        report = await ReportService.get(db, report_id)
        await ReportService._cleanup_report_publish_resources(db, report)

        report.is_deleted = True
        report.status = STATUS_DRAFT

        version_ids = [
            str(v) for v in (
                await db.execute(
                    select(ReportVersion.id).where(ReportVersion.template_id == report_id)
                )
            ).scalars().all()
        ]
        if version_ids:
            await db.execute(
                update(ReportVersion)
                .where(ReportVersion.id.in_(version_ids))
                .values(is_deleted=True)
            )
            await db.execute(
                update(ReportDataset)
                .where(ReportDataset.version_id.in_(version_ids))
                .values(is_deleted=True)
            )

        await db.commit()
        await MenuService.invalidate_cache()
        logger.info("报表删除成功: %s", report.code)
        return True

    @staticmethod
    async def batch_delete(db: AsyncSession, report_ids: List[str]) -> int:
        from core.menu.service import MenuService

        stmt = select(ReportTemplate).where(
            ReportTemplate.id.in_(report_ids),
            ReportTemplate.is_deleted == False,  # noqa: E712
        )
        reports = list((await db.execute(stmt)).scalars().all())
        for report in reports:
            await ReportService.delete(db, str(report.id))

        if reports:
            await MenuService.invalidate_cache()
        count = len(reports)
        logger.info("批量删除报表成功: %s 个", count)
        return count

    # ============ 发布 / 取消发布 ============

    @staticmethod
    async def publish(
            db: AsyncSession,
            report_id: str,
            publish_config: Dict[str, Any] = None,
    ) -> ReportTemplate:
        """
        发布：当前设计版本置为启用，原启用版本归档，并另起一个新的设计版本。
        """
        from core.menu.model import Menu
        from core.menu.service import MenuService

        report = await ReportService.get(db, report_id)
        publish_config = publish_config or {}

        design_version = await ReportService.get_design_version(db, str(report.id))

        # 原启用版本归档
        await db.execute(
            update(ReportVersion)
            .where(
                ReportVersion.template_id == str(report.id),
                ReportVersion.state == STATE_ACTIVE,
            )
            .values(state=STATE_ARCHIVED)
        )
        design_version.state = STATE_ACTIVE

        report.status = STATUS_PUBLISHED

        # 创建或更新菜单
        menu_path = f"{MENU_PATH_PREFIX}{report.code}"
        existing = (
            await db.execute(select(Menu).where(Menu.path == menu_path))
        ).scalar_one_or_none()

        menu_name = publish_config.get("menu_name") or publish_config.get("menuName") or report.name
        menu_icon = publish_config.get("menu_icon") or publish_config.get("menuIcon") or DEFAULT_MENU_ICON
        menu_order = publish_config.get("menu_order")
        if menu_order is None:
            menu_order = publish_config.get("menuOrder", 0)
        menu_parent_id = publish_config.get("menu_parent_id")
        if menu_parent_id is None:
            menu_parent_id = publish_config.get("menuParentId") or publish_config.get("parentId")

        if existing:
            existing.name = menu_name
            existing.title = menu_name
            if menu_parent_id is not None:
                existing.parent_id = menu_parent_id
            existing.icon = menu_icon
            existing.order = menu_order
            existing.type = "online_report"
            existing.component = MENU_COMPONENT
            existing.application_id = report.application_id
            logger.info("更新报表菜单: %s", report.code)
        else:
            db.add(Menu(
                application_id=report.application_id,
                name=menu_name,
                title=menu_name,
                path=menu_path,
                component=MENU_COMPONENT,
                type="online_report",
                parent_id=menu_parent_id,
                icon=menu_icon,
                order=menu_order,
            ))
            logger.info("创建报表菜单: %s", report.code)

        # 另起新的设计版本，供继续修改（publishSuccess: 发布成功，已创建新的设计版本）
        await ReportService._create_version(
            db, str(report.id), state=STATE_DRAFT, source=design_version
        )

        await db.commit()
        await db.refresh(report)
        await MenuService.invalidate_cache()
        logger.info("报表发布成功: %s", report.code)
        return report

    @staticmethod
    async def unpublish(db: AsyncSession, report_id: str) -> ReportTemplate:
        """取消发布：启用版本退回设计态，删除菜单"""
        from core.menu.service import MenuService

        report = await ReportService.get(db, report_id)
        if report.status != STATUS_PUBLISHED:
            raise ReportServiceException("报表未发布")

        await db.execute(
            update(ReportVersion)
            .where(
                ReportVersion.template_id == str(report.id),
                ReportVersion.state == STATE_ACTIVE,
            )
            .values(state=STATE_DRAFT)
        )
        report.status = STATUS_DRAFT

        await ReportService._cleanup_report_publish_resources(db, report)
        await db.commit()
        await db.refresh(report)
        await MenuService.invalidate_cache()
        logger.info("报表取消发布: %s", report.code)
        return report

    @staticmethod
    async def get_released_codes(db: AsyncSession, reports: List[ReportTemplate]) -> set:
        """批量判断哪些报表已发布菜单（列表页 has_release_menu 用）。"""
        from core.menu.model import Menu

        codes = [r.code for r in reports if r.code]
        if not codes:
            return set()

        paths = {f"{MENU_PATH_PREFIX}{code}": code for code in codes}
        rows = await db.execute(select(Menu.path).where(Menu.path.in_(list(paths.keys()))))
        found = {row[0] for row in rows}
        return {code for path, code in paths.items() if path in found}

    @staticmethod
    async def get_release_menu(db: AsyncSession, report_id: str) -> Optional[Dict[str, Any]]:
        """查询报表已发布的菜单（设计器"已发布菜单"提示用）"""
        from core.menu.model import Menu

        report = await ReportService.get(db, report_id)
        stmt = select(Menu).where(Menu.path == f"{MENU_PATH_PREFIX}{report.code}")
        menu = (await db.execute(stmt)).scalar_one_or_none()
        if not menu:
            return None
        return {
            "id": str(menu.id),
            "name": menu.name,
            "title": menu.title,
            "path": menu.path,
            "parent_id": menu.parent_id,
            "icon": menu.icon,
            "order": menu.order,
        }

    # ============ 复制 ============

    @staticmethod
    async def copy(
            db: AsyncSession,
            report_id: str,
            new_code: str,
            new_name: str = None,
            user_id: str = None,
    ) -> ReportTemplate:
        """复制报表（连同当前设计版本与数据集）"""
        source = await ReportService.get(db, report_id)
        new_code = (new_code or "").strip()
        if not new_code:
            raise ReportServiceException("新报表编码不能为空")

        stmt = select(ReportTemplate).where(
            ReportTemplate.code == new_code,
            ReportTemplate.is_deleted == False,  # noqa: E712
        )
        if (await db.execute(stmt)).scalar_one_or_none():
            raise ReportServiceException(f"报表编码已存在: {new_code}")

        report = ReportTemplate(
            application_id=source.application_id,
            name=new_name or f"{source.name}_副本",
            code=new_code,
            category=source.category,
            description=source.description,
            status=STATUS_DRAFT,
            allow_export=source.allow_export,
            allow_print=source.allow_print,
            allow_watermark=source.allow_watermark,
            watermark_config=_json_dict(source.watermark_config),
            sort=source.sort,
            sys_creator_id=user_id,
            sys_modifier_id=user_id,
        )
        db.add(report)
        await db.flush()

        design_version = await ReportService.get_design_version(db, str(source.id))
        new_version = await ReportService._create_version(
            db, str(report.id), state=STATE_DRAFT, source=design_version, user_id=user_id
        )
        for dataset in await ReportService.list_datasets(db, str(design_version.id)):
            db.add(ReportDataset(
                version_id=str(new_version.id),
                data_source_id=dataset.data_source_id,
                alias=dataset.alias,
                field_mapping=_json_dict(dataset.field_mapping),
                convert_config=_json_dict(dataset.convert_config),
                sort=dataset.sort,
                sys_creator_id=user_id,
                sys_modifier_id=user_id,
            ))

        await db.commit()
        await db.refresh(report)
        logger.info("报表复制成功: %s -> %s", source.code, new_code)
        return report

    @staticmethod
    async def copy_version(
            db: AsyncSession,
            version_id: str,
            user_id: str = None,
    ) -> ReportVersion:
        """复制版本为新设计版本"""
        source = await ReportService.get_version(db, version_id)
        if source.state == STATE_ACTIVE:
            raise ReportServiceException("启用中的版本不能复制，请先取消发布")

        new_version = await ReportService._create_version(
            db, source.template_id, state=STATE_DRAFT, source=source, user_id=user_id
        )
        for dataset in await ReportService.list_datasets(db, str(source.id)):
            db.add(ReportDataset(
                version_id=str(new_version.id),
                data_source_id=dataset.data_source_id,
                alias=dataset.alias,
                field_mapping=_json_dict(dataset.field_mapping),
                convert_config=_json_dict(dataset.convert_config),
                sort=dataset.sort,
                sys_creator_id=user_id,
                sys_modifier_id=user_id,
            ))

        await db.commit()
        await db.refresh(new_version)
        logger.info("报表版本复制成功: %s -> v%s", source.template_id, new_version.version)
        return new_version

    @staticmethod
    async def delete_version(db: AsyncSession, version_id: str) -> bool:
        """删除版本；启用中的版本不允许删除（i18n: 不能删除启用中的版本）"""
        version = await ReportService.get_version(db, version_id)
        if version.state == STATE_ACTIVE:
            raise ReportServiceException("不能删除启用中的版本")

        version.is_deleted = True
        await db.execute(
            update(ReportDataset)
            .where(ReportDataset.version_id == version_id)
            .values(is_deleted=True)
        )
        await db.commit()
        logger.info("报表版本删除成功: %s", version_id)
        return True

    # ============ 导入 / 导出 ============

    @staticmethod
    async def export_config(db: AsyncSession, report_id: str) -> Dict[str, Any]:
        """
        导出报表配置为可再次导入的 JSON。

        数据集额外写出 dataSourceCode：导入到别的应用时 id 无意义，按编码匹配。
        """
        report = await ReportService.get(db, report_id)
        version = await ReportService.get_design_version(db, str(report.id))
        datasets = await ReportService.list_datasets(db, str(version.id))
        data_source_map = await load_data_source_map(db, datasets)

        content = serialize_version_content(version)
        content.pop("id", None)
        content.pop("version", None)
        content.pop("state", None)
        content.pop("sys_create_datetime", None)
        content.pop("sys_update_datetime", None)

        return {
            "name": report.name,
            "code": report.code,
            "category": report.category or "",
            "description": report.description or "",
            "status": report.status or STATUS_DRAFT,
            "allow_export": bool(report.allow_export),
            "allow_print": bool(report.allow_print),
            "allow_watermark": bool(report.allow_watermark),
            "watermark_config": _json_dict(report.watermark_config),
            **content,
            "datasets": serialize_datasets(datasets, data_source_map),
        }

    @staticmethod
    async def check_import(db: AsyncSession, code: str) -> Dict[str, Any]:
        """导入预检查：编码是否冲突"""
        code_exists = False
        if code:
            stmt = select(ReportTemplate).where(
                ReportTemplate.code == code,
                ReportTemplate.is_deleted == False,  # noqa: E712
            )
            code_exists = (await db.execute(stmt)).scalar_one_or_none() is not None

        return {"code_exists": code_exists, "can_import": not code_exists}

    @staticmethod
    async def import_config(
            db: AsyncSession,
            data: Dict[str, Any],
            user_id: str = None,
    ) -> ReportTemplate:
        """导入报表配置（数据集按数据源编码重新匹配）"""
        for field in ("name", "code"):
            if not data.get(field):
                raise ReportServiceException(f"缺少必要字段: {field}")

        payload = dict(data)
        # 导入文件可能沿用另一套命名，统一转成 create 认识的形式
        for target, keys in (
            ("allow_export", ("allowExport",)),
            ("allow_print", ("allowPrint",)),
            ("allow_watermark", ("allowWatermark",)),
            ("watermark_config", ("watermarkConfig",)),
        ):
            value = _pick(data, *keys)
            if value is not None:
                payload[target] = value

        return await ReportService.create(db, payload, user_id)

    # ============ 分类 ============

    @staticmethod
    async def get_categories(db: AsyncSession) -> List[str]:
        stmt = (
            select(ReportTemplate.category)
            .where(
                ReportTemplate.is_deleted == False,  # noqa: E712
                ReportTemplate.category != "",
                ReportTemplate.category.isnot(None),
            )
            .distinct()
        )
        return [row[0] for row in (await db.execute(stmt)).fetchall()]
