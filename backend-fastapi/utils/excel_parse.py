"""
Excel 解析引擎

独立于 AI 节点，可被 excel_parse 节点、预览 API、表单导入等复用。
仅支持 .xlsx（openpyxl）。
"""
from __future__ import annotations

import csv
import io
import json
import re
import time
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from typing import Any, Dict, List, Optional, Tuple, Union

from openpyxl.utils import column_index_from_string
from openpyxl.utils.cell import coordinate_from_string

# ---------------------------------------------------------------------------
# Config / Result
# ---------------------------------------------------------------------------

DEFAULT_MAX_ROWS = 10000


@dataclass
class ColumnMapping:
    source: Union[str, int]
    target: str
    type: str = "string"
    required: bool = False
    transform: Optional[str] = None  # trim | upper | lower


@dataclass
class RangeDefinition:
    name: str
    range: str
    type: str = "string"
    has_header: bool = False
    orientation: str = "rows"
    column_mappings: List[ColumnMapping] = field(default_factory=list)


@dataclass
class ValidateConfig:
    min_rows: Optional[int] = None
    max_rows: Optional[int] = None
    required_columns: List[str] = field(default_factory=list)
    fail_on_empty: bool = False
    fail_on_error_row: bool = False


@dataclass
class ExcelParseConfig:
    parse_mode: str = "table"
    sheet: Union[str, int] = "first"
    multi_sheet_strategy: str = "separate"

    header_row: int = 1
    data_start_row: Optional[int] = None
    header_mode: str = "first_row"
    key_column: Union[str, int] = 0
    value_column: Union[str, int] = 1

    skip_empty_rows: bool = True
    trim_cells: bool = True
    data_only: bool = True
    max_rows: int = DEFAULT_MAX_ROWS

    column_mappings: List[ColumnMapping] = field(default_factory=list)
    ranges: List[RangeDefinition] = field(default_factory=list)
    validate: Optional[ValidateConfig] = None

    output_mode: str = "rows"
    text_format: str = "markdown"
    include_meta: bool = True
    include_errors: bool = True

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ExcelParseConfig":
        if not data:
            return cls()

        mappings = [
            ColumnMapping(
                source=m.get("source"),
                target=m.get("target", ""),
                type=m.get("type", "string"),
                required=bool(m.get("required", False)),
                transform=m.get("transform"),
            )
            for m in (data.get("column_mappings") or [])
            if m.get("target") and m.get("source") is not None and m.get("source") != ""
        ]

        ranges = []
        for r in data.get("ranges") or []:
            if not r.get("name") or not r.get("range"):
                continue
            sub_mappings = [
                ColumnMapping(
                    source=m.get("source"),
                    target=m.get("target", ""),
                    type=m.get("type", "string"),
                    required=bool(m.get("required", False)),
                    transform=m.get("transform"),
                )
                for m in (r.get("column_mappings") or [])
                if m.get("target") and m.get("source") is not None and m.get("source") != ""
            ]
            ranges.append(
                RangeDefinition(
                    name=r["name"],
                    range=r["range"],
                    type=r.get("type", "string"),
                    has_header=bool(r.get("has_header", False)),
                    orientation=r.get("orientation", "rows"),
                    column_mappings=sub_mappings,
                )
            )

        validate_raw = data.get("validate") or {}
        validate = ValidateConfig(
            min_rows=validate_raw.get("min_rows"),
            max_rows=validate_raw.get("max_rows"),
            required_columns=list(validate_raw.get("required_columns") or []),
            fail_on_empty=bool(validate_raw.get("fail_on_empty", False)),
            fail_on_error_row=bool(validate_raw.get("fail_on_error_row", False)),
        )

        data_start = data.get("data_start_row")
        header_row = int(data.get("header_row") or 1)

        key_column = data.get("key_column", 0)
        value_column = data.get("value_column", 1)
        if isinstance(key_column, str) and key_column.strip().isdigit():
            key_column = int(key_column.strip())
        if isinstance(value_column, str) and value_column.strip().isdigit():
            value_column = int(value_column.strip())

        return cls(
            parse_mode=data.get("parse_mode") or "table",
            sheet=data.get("sheet", "first"),
            multi_sheet_strategy=data.get("multi_sheet_strategy") or "separate",
            header_row=header_row,
            data_start_row=int(data_start) if data_start is not None else None,
            header_mode=data.get("header_mode") or "first_row",
            key_column=key_column,
            value_column=value_column,
            skip_empty_rows=bool(data.get("skip_empty_rows", True)),
            trim_cells=bool(data.get("trim_cells", True)),
            data_only=bool(data.get("data_only", True)),
            max_rows=int(data.get("max_rows") or DEFAULT_MAX_ROWS),
            column_mappings=mappings,
            ranges=ranges,
            validate=validate,
            output_mode=data.get("output_mode") or "rows",
            text_format=data.get("text_format") or "markdown",
            include_meta=bool(data.get("include_meta", True)),
            include_errors=bool(data.get("include_errors", True)),
        )


@dataclass
class ParseError:
    row: Optional[int] = None
    column: Optional[str] = None
    message: str = ""
    raw_value: Any = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "row": self.row,
            "column": self.column,
            "message": self.message,
            "raw_value": self.raw_value,
        }


@dataclass
class ExcelParseResult:
    success: bool = True
    meta: Dict[str, Any] = field(default_factory=dict)
    headers: List[str] = field(default_factory=list)
    rows: List[Dict[str, Any]] = field(default_factory=list)
    grid: Optional[Dict[str, Any]] = None
    text: Optional[str] = None
    sheets: Optional[Dict[str, Any]] = None
    scalar: Optional[Dict[str, Any]] = None
    errors: List[ParseError] = field(default_factory=list)
    error_message: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "success": self.success,
            "meta": self.meta,
            "headers": self.headers,
            "rows": self.rows,
            "grid": self.grid,
            "text": self.text,
            "sheets": self.sheets,
            "scalar": self.scalar,
            "errors": [e.to_dict() for e in self.errors],
            "error_message": self.error_message,
        }


# ---------------------------------------------------------------------------
# CellCoercer
# ---------------------------------------------------------------------------

_BOOL_TRUE = {"true", "1", "yes", "y", "是", "对", "真", "启用", "开启", "on"}
_BOOL_FALSE = {"false", "0", "no", "n", "否", "错", "假", "禁用", "关闭", "off"}


class CellCoercer:
    """单元格类型转换"""

    @staticmethod
    def apply_transform(value: Any, transform: Optional[str]) -> Any:
        if value is None or transform is None:
            return value
        if transform == "trim" and isinstance(value, str):
            return value.strip()
        if transform == "upper" and isinstance(value, str):
            return value.upper()
        if transform == "lower" and isinstance(value, str):
            return value.lower()
        return value

    @classmethod
    def coerce(
        cls,
        value: Any,
        target_type: str = "string",
        transform: Optional[str] = None,
        trim: bool = True,
    ) -> Tuple[Any, Optional[str]]:
        """返回 (converted_value, error_message)"""
        if value is None or (isinstance(value, str) and value.strip() == ""):
            return None, None

        value = cls.apply_transform(value, transform)
        if isinstance(value, str) and trim:
            value = value.strip()
            if value == "":
                return None, None

        t = (target_type or "string").lower()

        try:
            if t == "string":
                return str(value), None
            if t in ("integer", "int"):
                if isinstance(value, bool):
                    return int(value), None
                if isinstance(value, int):
                    return value, None
                if isinstance(value, float):
                    if value == int(value):
                        return int(value), None
                    return None, f"无法转换为整数: {value}"
                s = str(value).replace(",", "").strip()
                return int(float(s)), None
            if t in ("decimal", "number", "float"):
                if isinstance(value, (int, float, Decimal)):
                    return float(value), None
                s = str(value).replace(",", "").strip()
                return float(Decimal(s)), None
            if t == "boolean":
                if isinstance(value, bool):
                    return value, None
                s = str(value).strip().lower()
                if s in _BOOL_TRUE:
                    return True, None
                if s in _BOOL_FALSE:
                    return False, None
                return None, f"无法转换为布尔值: {value}"
            if t == "date":
                if isinstance(value, datetime):
                    return value.date().isoformat(), None
                if isinstance(value, date):
                    return value.isoformat(), None
                parsed = cls._parse_date(str(value))
                if parsed:
                    return parsed.isoformat(), None
                return None, f"无法转换为日期: {value}"
            if t == "datetime":
                if isinstance(value, datetime):
                    return value.isoformat(), None
                if isinstance(value, date):
                    return datetime(value.year, value.month, value.day).isoformat(), None
                parsed = cls._parse_datetime(str(value))
                if parsed:
                    return parsed.isoformat(), None
                return None, f"无法转换为日期时间: {value}"
            return str(value), None
        except (ValueError, InvalidOperation, TypeError) as exc:
            return None, f"无法转换为 {target_type}: {value} ({exc})"

    @staticmethod
    def _parse_date(s: str) -> Optional[date]:
        s = s.strip()
        for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%Y.%m.%d", "%d/%m/%Y", "%m/%d/%Y"):
            try:
                return datetime.strptime(s, fmt).date()
            except ValueError:
                continue
        if re.match(r"^\d{4}-\d{1,2}-\d{1,2}$", s):
            parts = s.split("-")
            return date(int(parts[0]), int(parts[1]), int(parts[2]))
        return None

    @staticmethod
    def _parse_datetime(s: str) -> Optional[datetime]:
        s = s.strip()
        for fmt in (
            "%Y-%m-%d %H:%M:%S",
            "%Y-%m-%d %H:%M",
            "%Y/%m/%d %H:%M:%S",
            "%Y/%m/%d %H:%M",
            "%Y-%m-%dT%H:%M:%S",
        ):
            try:
                return datetime.strptime(s, fmt)
            except ValueError:
                continue
        d = CellCoercer._parse_date(s)
        if d:
            return datetime(d.year, d.month, d.day)
        return None


# ---------------------------------------------------------------------------
# Workbook helpers
# ---------------------------------------------------------------------------

class WorkbookLoader:
    @staticmethod
    def load(content: bytes, data_only: bool = True, read_only: bool = True):
        from openpyxl import load_workbook

        return load_workbook(
            io.BytesIO(content),
            read_only=read_only,
            data_only=data_only,
        )

    @staticmethod
    def resolve_sheets(wb, sheet_spec: Union[str, int]) -> List[Any]:
        names = wb.sheetnames
        if not names:
            return []
        if sheet_spec == "all":
            return [wb[n] for n in names]
        if sheet_spec == "first":
            return [wb[names[0]]]
        if isinstance(sheet_spec, int):
            idx = sheet_spec
            if idx < 0 or idx >= len(names):
                raise ValueError(f"Sheet 索引超出范围: {idx}")
            return [wb[names[idx]]]
        if isinstance(sheet_spec, str) and sheet_spec.isdigit():
            idx = int(sheet_spec)
            if idx < 0 or idx >= len(names):
                raise ValueError(f"Sheet 索引超出范围: {idx}")
            return [wb[names[idx]]]
        if sheet_spec in names:
            return [wb[sheet_spec]]
        raise ValueError(f"未找到 Sheet: {sheet_spec}")

    @staticmethod
    def cell_raw(value: Any, trim: bool) -> Any:
        if value is None:
            return None
        if isinstance(value, str) and trim:
            return value.strip()
        return value

    @staticmethod
    def row_is_empty(row_values: List[Any]) -> bool:
        for v in row_values:
            if v is not None and str(v).strip() != "":
                return False
        return True


def _col_letter_to_index(col: str) -> int:
    return column_index_from_string(col.upper()) - 1


def _resolve_column_index(
    source: Union[str, int],
    headers: List[str],
) -> Optional[int]:
    if isinstance(source, int):
        return source
    if isinstance(source, str):
        s = source.strip()
        if s.isdigit():
            return int(s)
        if re.match(r"^[A-Za-z]+$", s):
            return _col_letter_to_index(s)
        for i, h in enumerate(headers):
            if str(h) == s:
                return i
    return None


def _parse_range_bounds(range_str: str) -> Tuple[int, int, int, int]:
    """返回 (min_row, max_row, min_col, max_col) 均为 1-based inclusive"""
    range_str = range_str.strip().upper()
    if ":" in range_str:
        start, end = range_str.split(":", 1)
    else:
        start = end = range_str
    sc, sr = coordinate_from_string(start)
    ec, er = coordinate_from_string(end)
    min_col = column_index_from_string(sc)
    max_col = column_index_from_string(ec)
    min_row = sr
    max_row = er
    if min_col > max_col:
        min_col, max_col = max_col, min_col
    if min_row > max_row:
        min_row, max_row = max_row, min_row
    return min_row, max_row, min_col, max_col


# ---------------------------------------------------------------------------
# Parsers
# ---------------------------------------------------------------------------

class GridParser:
    @staticmethod
    def parse(content: bytes) -> Dict[str, Any]:
        import io

        from openpyxl import load_workbook

        wb = load_workbook(io.BytesIO(content), read_only=True, data_only=True)
        ws = wb.active
        if ws is None:
            return {"rowsCount": 0, "colsCount": 0, "data": []}

        rows_data: List[List[Dict[str, Any]]] = []
        max_col = 0
        for row in ws.iter_rows(values_only=True):
            row_cells = []
            for cell in row:
                row_cells.append({"v": "" if cell is None else cell})
            if any(c.get("v") not in ("", None) for c in row_cells):
                rows_data.append(row_cells)
                max_col = max(max_col, len(row_cells))
        for row in rows_data:
            while len(row) < max_col:
                row.append({"v": ""})
        wb.close()
        return {
            "rowsCount": len(rows_data),
            "colsCount": max_col,
            "data": rows_data,
        }


class TableParser:
    def __init__(self, config: ExcelParseConfig):
        self.config = config
        self.coercer = CellCoercer()

    def parse_sheet(
        self,
        ws,
        sheet_name: str,
    ) -> Tuple[List[str], List[Dict[str, Any]], List[ParseError]]:
        cfg = self.config
        header_row = cfg.header_row
        data_start = cfg.data_start_row if cfg.data_start_row is not None else header_row + 1
        errors: List[ParseError] = []
        raw_rows: List[Tuple[int, List[Any]]] = []

        for row_idx, row in enumerate(ws.iter_rows(values_only=True), start=1):
            values = list(row)
            if row_idx < data_start:
                continue
            if cfg.skip_empty_rows and WorkbookLoader.row_is_empty(values):
                continue
            raw_rows.append((row_idx, values))
            if len(raw_rows) >= cfg.max_rows:
                break

        headers: List[str] = []
        if cfg.header_mode == "none":
            max_cols = max((len(r[1]) for r in raw_rows), default=0)
            headers = [f"col_{i}" for i in range(max_cols)]
        else:
            header_values: List[Any] = []
            for row_idx, row in enumerate(ws.iter_rows(values_only=True), start=1):
                if row_idx == header_row:
                    header_values = [
                        WorkbookLoader.cell_raw(v, cfg.trim_cells) for v in row
                    ]
                    break
            headers = [
                str(h) if h is not None and str(h).strip() else f"col_{i}"
                for i, h in enumerate(header_values)
            ]

        if cfg.parse_mode == "column_mapping" and cfg.column_mappings:
            return self._parse_with_mappings(headers, raw_rows, errors)

        rows: List[Dict[str, Any]] = []
        for row_idx, values in raw_rows:
            record: Dict[str, Any] = {"__row_index": row_idx}
            for i, h in enumerate(headers):
                val = values[i] if i < len(values) else None
                val = WorkbookLoader.cell_raw(val, cfg.trim_cells)
                record[h] = val
            rows.append(record)

        return headers, rows, errors

    def _parse_with_mappings(
        self,
        headers: List[str],
        raw_rows: List[Tuple[int, List[Any]]],
        errors: List[ParseError],
    ) -> Tuple[List[str], List[Dict[str, Any]], List[ParseError]]:
        mappings = self.config.column_mappings
        out_headers = [m.target for m in mappings]
        resolved: List[Tuple[ColumnMapping, Optional[int]]] = []
        for m in mappings:
            idx = _resolve_column_index(m.source, headers)
            resolved.append((m, idx))

        rows: List[Dict[str, Any]] = []
        for row_idx, values in raw_rows:
            record: Dict[str, Any] = {"__row_index": row_idx}
            for mapping, col_idx in resolved:
                raw = values[col_idx] if col_idx is not None and col_idx < len(values) else None
                raw = WorkbookLoader.cell_raw(raw, self.config.trim_cells)

                if mapping.required and (raw is None or str(raw).strip() == ""):
                    errors.append(
                        ParseError(
                            row=row_idx,
                            column=mapping.target,
                            message="必填字段为空",
                            raw_value=raw,
                        )
                    )
                    record[mapping.target] = None
                    continue

                converted, err = self.coercer.coerce(
                    raw,
                    mapping.type,
                    mapping.transform,
                    trim=self.config.trim_cells,
                )
                if err:
                    errors.append(
                        ParseError(
                            row=row_idx,
                            column=mapping.target,
                            message=err,
                            raw_value=raw,
                        )
                    )
                record[mapping.target] = converted
            rows.append(record)

        return out_headers, rows, errors


class KeyValueParser:
    def __init__(self, config: ExcelParseConfig):
        self.config = config
        self.coercer = CellCoercer()

    def parse_sheet(self, ws) -> Tuple[Dict[str, Any], List[ParseError]]:
        cfg = self.config
        errors: List[ParseError] = []
        result: Dict[str, Any] = {}

        key_idx = (
            _col_letter_to_index(str(cfg.key_column))
            if isinstance(cfg.key_column, str) and re.match(r"^[A-Za-z]+$", str(cfg.key_column))
            else int(cfg.key_column)
        )
        val_idx = (
            _col_letter_to_index(str(cfg.value_column))
            if isinstance(cfg.value_column, str) and re.match(r"^[A-Za-z]+$", str(cfg.value_column))
            else int(cfg.value_column)
        )

        for row_idx, row in enumerate(ws.iter_rows(values_only=True), start=1):
            values = list(row)
            if WorkbookLoader.row_is_empty(values):
                continue
            key_raw = values[key_idx] if key_idx < len(values) else None
            val_raw = values[val_idx] if val_idx < len(values) else None
            key_raw = WorkbookLoader.cell_raw(key_raw, cfg.trim_cells)
            val_raw = WorkbookLoader.cell_raw(val_raw, cfg.trim_cells)
            if key_raw is None or str(key_raw).strip() == "":
                continue
            key_str = str(key_raw).strip()
            converted, err = self.coercer.coerce(val_raw, "string", trim=cfg.trim_cells)
            if err:
                errors.append(ParseError(row=row_idx, column=key_str, message=err, raw_value=val_raw))
            result[key_str] = converted

        return result, errors


class RangeParser:
    def __init__(self, config: ExcelParseConfig):
        self.config = config
        self.coercer = CellCoercer()
        self.table_parser = TableParser(config)

    def parse_sheet(self, ws) -> Tuple[Dict[str, Any], List[ParseError]]:
        cfg = self.config
        errors: List[ParseError] = []
        scalar: Dict[str, Any] = {}

        for rdef in cfg.ranges:
            min_row, max_row, min_col, max_col = _parse_range_bounds(rdef.range)

            if ":" not in rdef.range.upper() or (min_row == max_row and min_col == max_col):
                cell = ws.cell(row=min_row, column=min_col)
                raw = WorkbookLoader.cell_raw(cell.value, cfg.trim_cells)
                converted, err = self.coercer.coerce(raw, rdef.type, trim=cfg.trim_cells)
                if err:
                    errors.append(
                        ParseError(row=min_row, column=rdef.name, message=err, raw_value=raw)
                    )
                scalar[rdef.name] = converted
                continue

            sub_rows: List[Tuple[int, List[Any]]] = []
            for row_idx in range(min_row, max_row + 1):
                row_values = []
                for col_idx in range(min_col, max_col + 1):
                    val = ws.cell(row=row_idx, column=col_idx).value
                    row_values.append(WorkbookLoader.cell_raw(val, cfg.trim_cells))
                if cfg.skip_empty_rows and WorkbookLoader.row_is_empty(row_values):
                    continue
                sub_rows.append((row_idx, row_values))
                if len(sub_rows) >= cfg.max_rows:
                    break

            if rdef.column_mappings:
                headers_row = sub_rows[0][1] if rdef.has_header and sub_rows else []
                headers = [str(h) if h is not None else f"col_{i}" for i, h in enumerate(headers_row)]
                data_rows = sub_rows[1:] if rdef.has_header else sub_rows
                saved_mappings = cfg.column_mappings
                cfg.column_mappings = rdef.column_mappings
                try:
                    out_headers, rows, _ = self.table_parser._parse_with_mappings(
                        headers, data_rows, errors
                    )
                finally:
                    cfg.column_mappings = saved_mappings
                scalar[rdef.name] = {"headers": out_headers, "rows": rows}
            else:
                headers: List[str] = []
                if rdef.has_header and sub_rows:
                    headers = [
                        str(h) if h is not None and str(h).strip() else f"col_{i}"
                        for i, h in enumerate(sub_rows[0][1])
                    ]
                    data_rows = sub_rows[1:]
                else:
                    max_cols = max((len(r[1]) for r in sub_rows), default=0)
                    headers = [f"col_{i}" for i in range(max_cols)]
                    data_rows = sub_rows
                rows = []
                for row_idx, values in data_rows:
                    record = {"__row_index": row_idx}
                    for i, h in enumerate(headers):
                        record[h] = values[i] if i < len(values) else None
                    rows.append(record)
                scalar[rdef.name] = {"headers": headers, "rows": rows}

        return scalar, errors


class ParseValidator:
    @staticmethod
    def _count_data_rows(
        rows: List[Dict[str, Any]],
        sheets: Optional[Dict[str, Any]] = None,
    ) -> int:
        total = len(rows)
        if sheets:
            for sheet_data in sheets.values():
                if isinstance(sheet_data, dict):
                    total += len(sheet_data.get("rows") or [])
        return total

    @staticmethod
    def _has_any_data(
        rows: List[Dict[str, Any]],
        sheets: Optional[Dict[str, Any]] = None,
        scalar: Optional[Dict[str, Any]] = None,
    ) -> bool:
        if rows:
            return True
        if scalar:
            return True
        if not sheets:
            return False
        for sheet_data in sheets.values():
            if not isinstance(sheet_data, dict):
                continue
            if sheet_data.get("rows") or sheet_data.get("scalar"):
                return True
        return False

    @staticmethod
    def validate(
        config: ExcelParseConfig,
        headers: List[str],
        rows: List[Dict[str, Any]],
        errors: List[ParseError],
        sheets: Optional[Dict[str, Any]] = None,
        scalar: Optional[Dict[str, Any]] = None,
    ) -> Optional[str]:
        v = config.validate
        if not v:
            return None

        if v.fail_on_empty and not ParseValidator._has_any_data(rows, sheets, scalar):
            return "解析结果为空"

        row_count = ParseValidator._count_data_rows(rows, sheets)
        if v.min_rows is not None and row_count < v.min_rows:
            return f"数据行数 {row_count} 少于最小要求 {v.min_rows}"

        if v.max_rows is not None and row_count > v.max_rows:
            return f"数据行数 {row_count} 超过最大限制 {v.max_rows}"

        for col in v.required_columns:
            if col not in headers:
                return f"缺少必填列: {col}"
            for row in rows:
                val = row.get(col)
                if val is None or (isinstance(val, str) and val.strip() == ""):
                    return f"列 {col} 存在空值"

        if v.fail_on_error_row and errors:
            return f"存在 {len(errors)} 个行级解析错误"

        return None


class TextFormatter:
    @staticmethod
    def format_rows(
        headers: List[str],
        rows: List[Dict[str, Any]],
        fmt: str = "markdown",
    ) -> str:
        display_headers = [h for h in headers if not h.startswith("__")]
        if fmt == "json":
            data = [{h: r.get(h) for h in display_headers} for r in rows]
            return json.dumps(data, ensure_ascii=False, indent=2)
        if fmt == "csv":
            buf = io.StringIO()
            writer = csv.writer(buf)
            writer.writerow(display_headers)
            for r in rows:
                writer.writerow([r.get(h, "") for h in display_headers])
            return buf.getvalue()
        # markdown
        if not display_headers:
            return ""
        lines = [
            "| " + " | ".join(display_headers) + " |",
            "| " + " | ".join("---" for _ in display_headers) + " |",
        ]
        for r in rows:
            cells = [str(r.get(h, "") if r.get(h) is not None else "") for h in display_headers]
            lines.append("| " + " | ".join(cells) + " |")
        return "\n".join(lines)


# ---------------------------------------------------------------------------
# Engine
# ---------------------------------------------------------------------------

class ExcelParseEngine:
    def parse(
        self,
        content: bytes,
        config: ExcelParseConfig,
        *,
        file_id: Optional[str] = None,
        file_name: Optional[str] = None,
        file_size: Optional[int] = None,
    ) -> ExcelParseResult:
        start = time.perf_counter()
        result = ExcelParseResult()

        try:
            if config.parse_mode == "grid":
                grid = GridParser.parse(content)
                result.grid = grid
                result.meta = self._build_meta(
                    config, file_id, file_name, file_size, None, wb_names=[], elapsed=start
                )
                result.meta["row_count"] = grid.get("rowsCount", 0)
                result.meta["column_count"] = grid.get("colsCount", 0)
                return result

            use_read_only = config.parse_mode != "range"
            wb = WorkbookLoader.load(content, data_only=config.data_only, read_only=use_read_only)
            sheet_names = list(wb.sheetnames)

            if config.parse_mode == "range":
                sheets = WorkbookLoader.resolve_sheets(wb, config.sheet)
                ws = sheets[0]
                scalar, errors = RangeParser(config).parse_sheet(ws)
                result.scalar = scalar
                result.errors = errors
                result.meta = self._build_meta(
                    config, file_id, file_name, file_size, ws.title, sheet_names, start
                )
                err = ParseValidator.validate(config, [], [], errors, scalar=scalar)
                if err:
                    result.success = False
                    result.error_message = err
                elif config.validate and config.validate.fail_on_error_row and errors:
                    result.success = False
                    result.error_message = f"存在 {len(errors)} 个行级解析错误"
                wb.close()
                return result

            if config.sheet == "all" and config.multi_sheet_strategy != "first_only":
                return self._parse_multi_sheet(
                    wb, config, result, file_id, file_name, file_size, sheet_names, start
                )

            sheets = WorkbookLoader.resolve_sheets(wb, config.sheet)
            ws = sheets[0]

            if config.parse_mode == "key_value":
                scalar, errors = KeyValueParser(config).parse_sheet(ws)
                result.scalar = scalar
                result.errors = errors
                result.meta = self._build_meta(
                    config, file_id, file_name, file_size, ws.title, sheet_names, start
                )
                if config.validate and config.validate.fail_on_empty and not scalar:
                    result.success = False
                    result.error_message = "解析结果为空"
                elif config.validate:
                    val_err = ParseValidator.validate(
                        config, [], [], errors, scalar=scalar
                    )
                    if val_err:
                        result.success = False
                        result.error_message = val_err
            else:
                parser = TableParser(config)
                headers, rows, errors = parser.parse_sheet(ws, ws.title)
                result.headers = headers
                result.rows = rows
                result.errors = errors
                result.meta = self._build_meta(
                    config, file_id, file_name, file_size, ws.title, sheet_names, start
                )
                result.meta["row_count"] = len(rows)
                result.meta["column_count"] = len(headers)
                if len(rows) >= config.max_rows:
                    result.meta.setdefault("warnings", []).append(
                        f"数据行数已达到 max_rows 上限 ({config.max_rows})，可能被截断"
                    )

                val_err = ParseValidator.validate(config, headers, rows, errors)
                if val_err:
                    result.success = False
                    result.error_message = val_err

            wb.close()

            if result.success and config.validate and config.validate.fail_on_error_row and result.errors:
                result.success = False
                result.error_message = f"存在 {len(result.errors)} 个行级解析错误"

        except Exception as exc:
            result.success = False
            result.error_message = str(exc)

        elapsed_ms = int((time.perf_counter() - start) * 1000)
        if result.meta:
            result.meta["elapsed_ms"] = elapsed_ms

        return result

    def _parse_multi_sheet(
        self,
        wb,
        config: ExcelParseConfig,
        result: ExcelParseResult,
        file_id,
        file_name,
        file_size,
        sheet_names,
        start,
    ) -> ExcelParseResult:
        sheets_data: Dict[str, Any] = {}
        all_errors: List[ParseError] = []
        merged_headers: List[str] = []
        merged_rows: List[Dict[str, Any]] = []

        for name in sheet_names:
            ws = wb[name]
            if config.parse_mode == "key_value":
                scalar, errors = KeyValueParser(config).parse_sheet(ws)
                if scalar:
                    sheets_data[name] = {"scalar": scalar}
                all_errors.extend(errors)
                continue

            parser = TableParser(config)
            headers, rows, errors = parser.parse_sheet(ws, name)
            if not rows and config.skip_empty_rows:
                continue

            all_errors.extend(errors)

            if config.multi_sheet_strategy == "separate":
                sheets_data[name] = {"headers": headers, "rows": rows}
            elif config.multi_sheet_strategy == "merge_by_header":
                if not merged_headers:
                    merged_headers = headers
                for row in rows:
                    row = dict(row)
                    row["__sheet"] = name
                    merged_rows.append(row)

        wb.close()

        if config.multi_sheet_strategy == "merge_by_header":
            result.headers = merged_headers + (["__sheet"] if merged_rows else [])
            result.rows = merged_rows
        else:
            result.sheets = sheets_data

        result.errors = all_errors
        result.meta = self._build_meta(
            config, file_id, file_name, file_size, None, sheet_names, start
        )
        result.meta["row_count"] = len(result.rows) if result.rows else sum(
            len(v.get("rows") or []) for v in (result.sheets or {}).values()
        )

        val_err = ParseValidator.validate(
            config, result.headers, result.rows, all_errors, sheets=result.sheets
        )
        if val_err:
            result.success = False
            result.error_message = val_err
        elif config.validate and config.validate.fail_on_error_row and all_errors:
            result.success = False
            result.error_message = f"存在 {len(all_errors)} 个行级解析错误"

        return result

    @staticmethod
    def _build_meta(
        config,
        file_id,
        file_name,
        file_size,
        sheet_name,
        wb_names,
        elapsed,
    ) -> Dict[str, Any]:
        return {
            "file_id": file_id,
            "file_name": file_name,
            "file_size": file_size,
            "sheet_name": sheet_name,
            "sheet_names": wb_names,
            "parse_mode": config.parse_mode,
            "elapsed_ms": int((time.perf_counter() - elapsed) * 1000),
        }

    @staticmethod
    def build_output_payload(result: ExcelParseResult, config: ExcelParseConfig) -> Any:
        """按 output_mode 组装节点输出"""
        include_meta = config.include_meta
        include_errors = config.include_errors

        if config.output_mode == "grid":
            grid = result.grid
            if grid is None and result.rows:
                grid = _rows_to_grid(result.rows, result.headers)
            payload: Dict[str, Any] = {"grid": grid}
            if include_meta:
                payload["meta"] = result.meta
            return payload

        if config.output_mode == "text":
            if result.sheets is not None:
                return json.dumps(result.sheets, ensure_ascii=False, indent=2)
            if result.scalar is not None and config.parse_mode in ("key_value", "range"):
                return json.dumps(result.scalar, ensure_ascii=False, indent=2)
            if result.grid is not None:
                return json.dumps(result.grid, ensure_ascii=False, indent=2)
            text = TextFormatter.format_rows(
                result.headers, result.rows, config.text_format
            )
            return text

        if config.output_mode == "full":
            d = result.to_dict()
            if not include_errors:
                d.pop("errors", None)
            return d

        # rows (default)
        payload = {
            "headers": result.headers,
            "rows": result.rows,
        }
        if result.grid is not None:
            payload["grid"] = result.grid
        if result.sheets is not None:
            payload["sheets"] = result.sheets
        if result.scalar is not None:
            payload["scalar"] = result.scalar
        if include_meta:
            payload["meta"] = result.meta
        if include_errors and result.errors:
            payload["errors"] = [e.to_dict() for e in result.errors]
        return payload


def _rows_to_grid(rows: List[Dict[str, Any]], headers: List[str]) -> Dict[str, Any]:
    display_headers = [h for h in headers if not str(h).startswith("__")]
    if not display_headers and rows:
        display_headers = [
            k for k in rows[0].keys() if not str(k).startswith("__")
        ]
    data = []
    for row in rows:
        data.append([
            {"v": row.get(h) if row.get(h) is not None else ""}
            for h in display_headers
        ])
    return {
        "rowsCount": len(data),
        "colsCount": len(display_headers),
        "data": data,
    }
