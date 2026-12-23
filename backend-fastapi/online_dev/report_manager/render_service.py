#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
报表取数与导出

职责边界（里程碑 1）：
- 取数：按版本里的数据集定义，逐个执行绑定的数据源，返回 {别名: 行列表}
- 导出：把取数结果写成 Excel（每个数据集一个 sheet）

注意：这里**还没有**实现单元格扩展引擎（分组/汇总/表达式/父子格/分栏），
那部分要按快照的单元格绑定做二次渲染，属于里程碑 2。
本文件的导出只保证"取数正确、可核对"，不保证版式与设计器所见一致。
"""
import io
import logging
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy.ext.asyncio import AsyncSession

from online_dev.report_manager.model import ReportTemplate, ReportVersion
from online_dev.report_manager.service import (
    STATE_ACTIVE,
    ReportDataset,
    ReportService,
    ReportServiceException,
)

logger = logging.getLogger(__name__)

# 单个数据集取数上限，防止误配的 SQL 把服务拖垮
MAX_ROWS_PER_DATASET = 20000


# ============ 版本定位 ============

async def resolve_version(
        db: AsyncSession,
        identifier: str,
        prefer_active: bool = True,
) -> Tuple[ReportTemplate, ReportVersion]:
    """
    把前端传来的标识解析成 (报表, 版本)。

    前端不同接口传的东西不一样（versionId / templateId / reportId / code），
    这里按"版本ID → 报表ID → 报表编码"依次尝试，因此调用方不必关心传的是哪种。
    """
    if not identifier:
        raise ReportServiceException("缺少报表标识")

    identifier = str(identifier)

    # 1) 当作版本 ID
    try:
        version = await ReportService.get_version(db, identifier)
        report = await ReportService.get(db, version.template_id)
        return report, version
    except ReportServiceException:
        pass

    # 2) 当作报表 ID / 编码
    report: Optional[ReportTemplate] = None
    try:
        report = await ReportService.get(db, identifier)
    except ReportServiceException:
        try:
            report = await ReportService.get_by_code(db, identifier)
        except ReportServiceException:
            report = None

    if report is None:
        raise ReportServiceException(f"报表不存在: {identifier}")

    if prefer_active:
        active = await ReportService.get_active_version(db, str(report.id))
        if active is not None:
            return report, active

    return report, await ReportService.get_design_version(db, str(report.id))


# ============ 取数 ============

async def _run_dataset(
        db: AsyncSession,
        dataset: ReportDataset,
        params: Dict[str, Any],
) -> List[Dict[str, Any]]:
    """执行单个数据集，返回规整后的行列表。"""
    from core.data_source.service import DataSourceService

    raw = await DataSourceService.execute_by_id(
        db,
        str(dataset.data_source_id),
        params or {},
        max_rows=MAX_ROWS_PER_DATASET,
    )

    # 数据源可能返回 list / dict / 标量，统一成行列表
    if raw is None:
        return []
    if isinstance(raw, dict):
        for key in ("list", "rows", "items", "records", "data"):
            candidate = raw.get(key)
            if isinstance(candidate, list):
                raw = candidate
                break
        else:
            raw = [raw]
    if not isinstance(raw, list):
        raw = [raw]

    rows: List[Dict[str, Any]] = []
    for item in raw:
        if isinstance(item, dict):
            rows.append(item)
        else:
            rows.append({"value": item})
    return rows


def _apply_field_mapping(
        rows: List[Dict[str, Any]],
        field_mapping: Any,
) -> Tuple[List[Dict[str, Any]], List[str]]:
    """
    按数据集的字段映射把源字段改名为设计器里用的别名。

    fieldMapping 支持两种形态：
      {"源字段": "目标字段"}                      —— 直接映射
      [{"sourceField": "...", "targetField": "..."}] —— 设计器字段映射面板
    """
    mapping: Dict[str, str] = {}
    if isinstance(field_mapping, dict):
        mapping = {str(k): str(v) for k, v in field_mapping.items() if v}
    elif isinstance(field_mapping, list):
        for item in field_mapping:
            if not isinstance(item, dict):
                continue
            source = item.get("sourceField") or item.get("source_field")
            target = item.get("targetField") or item.get("target_field")
            if source and target:
                mapping[str(source)] = str(target)

    if mapping:
        rows = [
            {mapping.get(key, key): value for key, value in row.items()}
            for row in rows
        ]

    columns: List[str] = []
    for row in rows[:1]:
        columns = list(row.keys())
    return rows, columns


async def execute_datasets(
        db: AsyncSession,
        version_id: str,
        params: Dict[str, Any] = None,
        fail_fast: bool = False,
) -> Dict[str, Any]:
    """
    执行某版本下所有数据集。

    默认不因单个数据集失败而中断（预览场景下让用户看到哪些数据集有问题），
    fail_fast=True 时（导出场景）直接抛错。
    """
    datasets = await ReportService.list_datasets(db, version_id)

    result: Dict[str, Any] = {}
    errors: List[Dict[str, str]] = []

    for dataset in datasets:
        alias = dataset.alias or str(dataset.id)
        try:
            rows = await _run_dataset(db, dataset, params or {})
            rows, columns = _apply_field_mapping(rows, dataset.field_mapping)
            result[alias] = {"columns": columns, "rows": rows, "rowCount": len(rows)}
        except Exception as exc:  # 数据源执行错误要带回前端，不能吞掉
            logger.warning("报表数据集执行失败: alias=%s, %s", alias, exc)
            if fail_fast:
                raise ReportServiceException(f"数据集「{alias}」执行失败: {exc}") from exc
            errors.append({"alias": alias, "message": str(exc)})

    return {"datasets": result, "errors": errors}


def build_query_list(version: ReportVersion) -> List[Any]:
    """查询条件定义（设计器配置的 queryList，运行时由前端渲染筛选控件）"""
    from app.db_dialect import coerce_json_column_value

    value = coerce_json_column_value(version.query_list, [])
    return value if isinstance(value, list) else []


# ============ 导出 Excel ============

async def export_excel(
        db: AsyncSession,
        version: ReportVersion,
        params: Dict[str, Any] = None,
) -> bytes:
    """
    把取数结果写成 xlsx，每个数据集一个 sheet。

    里程碑 1 的临时实现：只保证数据正确、可核对，版式不等于设计器所见。
    """
    from openpyxl import Workbook
    from openpyxl.styles import Font

    payload = await execute_datasets(db, str(version.id), params, fail_fast=True)
    datasets = payload["datasets"]

    if not datasets:
        raise ReportServiceException("该报表还没有配置数据集，无法导出")

    workbook = Workbook()
    workbook.remove(workbook.active)

    header_font = Font(bold=True)

    for alias, data in datasets.items():
        title = (alias or "数据集")[:31]  # Excel sheet 名上限 31 字符
        sheet = workbook.create_sheet(title=title)

        columns = data.get("columns") or []
        rows = data.get("rows") or []

        if not columns:
            sheet.append(["(无数据)"])
            continue

        sheet.append(columns)
        for cell in sheet[1]:
            cell.font = header_font

        for row in rows:
            sheet.append([row.get(column) for column in columns])

        sheet.freeze_panes = "A2"

    buffer = io.BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()
