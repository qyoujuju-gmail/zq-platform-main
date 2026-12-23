#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
段式编码生成引擎
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional, Set

from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from core.code_generator.model import CodeReservedNumber, CodeSequence
from core.code_generator.sequence_utils import merge_duplicate_sequences, pick_canonical_sequence


@dataclass
class SegmentResolveResult:
    """段解析结果"""
    parts: List[str] = field(default_factory=list)
    segment_values: List[str] = field(default_factory=list)
    composition_key: str = ""
    incomplete: bool = False
    missing_fields: List[str] = field(default_factory=list)
    serial_segment: Optional[Dict[str, Any]] = None
    serial_index: Optional[int] = None


class SegmentCodeEngine:
    """段式编码引擎"""

    @staticmethod
    def parse_reserved_ranges(text: str) -> Set[int]:
        """解析预留号格式: 5,6-10,23,34"""
        result: Set[int] = set()
        if not text or not text.strip():
            return result

        for part in text.split(","):
            part = part.strip()
            if not part:
                continue
            if "-" in part:
                bounds = part.split("-", 1)
                if len(bounds) != 2:
                    continue
                try:
                    start = int(bounds[0].strip())
                    end = int(bounds[1].strip())
                except ValueError:
                    continue
                if start <= end:
                    result.update(range(start, end + 1))
                else:
                    result.update(range(end, start + 1))
            else:
                try:
                    result.add(int(part))
                except ValueError:
                    continue
        return result

    @staticmethod
    def validate_reserved_format(text: str) -> bool:
        """校验预留号格式"""
        if not text or not text.strip():
            return False
        pattern = r"^\s*\d+(\s*-\s*\d+)?(\s*,\s*\d+(\s*-\s*\d+)?)*\s*$"
        return bool(re.match(pattern, text))

    @staticmethod
    def get_date_key(reset_rule: str, now: Optional[datetime] = None) -> str:
        now = now or datetime.now()
        if reset_rule == "daily":
            return now.strftime("%Y%m%d")
        if reset_rule == "monthly":
            return now.strftime("%Y%m")
        if reset_rule == "yearly":
            return now.strftime("%Y")
        return ""

    @staticmethod
    def _resolve_year(segment: Dict[str, Any], now: datetime) -> str:
        year_format = segment.get("yearFormat") or "YYYY"
        if year_format == "YY":
            return now.strftime("%y")
        return now.strftime("%Y")

    @staticmethod
    def _resolve_month(segment: Dict[str, Any], now: datetime) -> str:
        pad_zero = segment.get("padZero", True)
        month = now.month
        return str(month).zfill(2) if pad_zero else str(month)

    @staticmethod
    def _resolve_day(segment: Dict[str, Any], now: datetime) -> str:
        pad_zero = segment.get("padZero", True)
        day = now.day
        return str(day).zfill(2) if pad_zero else str(day)

    @staticmethod
    def _normalize_field_value(value: Any) -> str:
        if value is None:
            return ""
        if isinstance(value, list):
            return ",".join(str(v) for v in value if v is not None and str(v) != "")
        return str(value)

    @staticmethod
    def _field_value_tokens(raw_value: Any) -> List[str]:
        if isinstance(raw_value, list):
            return [str(v) for v in raw_value if v is not None and str(v) != ""]
        if raw_value is None or raw_value == "":
            return []
        return [str(raw_value)]

    @staticmethod
    def _resolve_alias_token(
        token: str,
        alias_map: Dict[str, str],
        label: Optional[str] = None,
    ) -> str:
        if label:
            alias = alias_map.get(label)
            if alias:
                return alias
        alias = alias_map.get(token)
        if alias:
            return alias
        return label if label else token

    @staticmethod
    def _resolve_field_segment(
        segment: Dict[str, Any],
        form_context: Dict[str, Any],
        field_labels: Optional[Dict[str, str]] = None,
    ) -> tuple[str, bool]:
        source_field = segment.get("sourceField") or ""
        if not source_field:
            return "", True

        raw_value = form_context.get(source_field)
        if raw_value is None or raw_value == "" or (
            isinstance(raw_value, list) and len(raw_value) == 0
        ):
            return "", True

        value_source = segment.get("valueSource") or "value"
        alias_map = segment.get("aliasMap") or {}
        tokens = SegmentCodeEngine._field_value_tokens(raw_value)
        if not tokens:
            return "", True

        labels = field_labels or {}
        joined_label = labels.get(source_field) or ""
        label_parts: List[str] = []
        if joined_label and isinstance(raw_value, list):
            label_parts = [part.strip() for part in joined_label.split(",") if part.strip()]
            if len(label_parts) != len(tokens):
                label_parts = []

        resolved: List[str] = []
        for index, token in enumerate(tokens):
            label = label_parts[index] if label_parts else None
            if value_source == "label" and label:
                resolved.append(
                    SegmentCodeEngine._resolve_alias_token(token, alias_map, label)
                )
            elif value_source == "alias":
                resolved.append(
                    SegmentCodeEngine._resolve_alias_token(token, alias_map)
                )
            else:
                resolved.append(
                    SegmentCodeEngine._resolve_alias_token(token, alias_map)
                )

        return ",".join(resolved), False

    @staticmethod
    def _resolve_browse_segment(
        segment: Dict[str, Any],
        form_context: Dict[str, Any],
    ) -> tuple[str, bool]:
        source_field = segment.get("sourceField") or ""
        if not source_field:
            return "", True

        raw_value = form_context.get(source_field)
        if raw_value is None or raw_value == "":
            return "", True

        browse_code_field = segment.get("browseCodeField") or "code"
        alias_map = segment.get("aliasMap") or {}

        if isinstance(raw_value, dict):
            code_val = raw_value.get(browse_code_field) or raw_value.get("value") or ""
            if not code_val:
                return "", True
            key = str(code_val)
            alias = alias_map.get(key)
            return alias if alias else key, False

        key = str(raw_value)
        alias = alias_map.get(key)
        return alias if alias else key, False

    @classmethod
    def resolve_segments(
        cls,
        segments: List[Dict[str, Any]],
        form_context: Optional[Dict[str, Any]] = None,
        separator: str = "",
        field_labels: Optional[Dict[str, str]] = None,
        now: Optional[datetime] = None,
        include_serial_placeholder: bool = False,
        serial_placeholder: str = "???",
    ) -> SegmentResolveResult:
        """解析各段文本与 composition_key（不含流水号段）"""
        form_context = form_context or {}
        now = now or datetime.now()
        result = SegmentResolveResult()
        composition_parts: List[str] = []
        missing: List[str] = []

        for segment in segments:
            seg_type = segment.get("type")
            if seg_type == "serial":
                result.serial_segment = segment
                result.serial_index = len(result.parts)
                if include_serial_placeholder:
                    result.parts.append(serial_placeholder)
                    result.segment_values.append(serial_placeholder)
                continue

            value = ""
            incomplete = False

            if seg_type == "string":
                value = segment.get("value") or ""
            elif seg_type == "year":
                value = cls._resolve_year(segment, now)
            elif seg_type == "month":
                value = cls._resolve_month(segment, now)
            elif seg_type == "day":
                value = cls._resolve_day(segment, now)
            elif seg_type == "field":
                value, incomplete = cls._resolve_field_segment(
                    segment, form_context, field_labels
                )
                if incomplete:
                    missing.append(segment.get("sourceField") or "field")
            elif seg_type == "browse":
                value, incomplete = cls._resolve_browse_segment(segment, form_context)
                if incomplete:
                    missing.append(segment.get("sourceField") or "browse")
            else:
                value = segment.get("value") or ""

            if incomplete:
                result.incomplete = True

            result.parts.append(value)
            result.segment_values.append(value)
            composition_parts.append(value)

        result.missing_fields = missing
        result.composition_key = separator.join(composition_parts)
        return result

    @classmethod
    def build_preview_code(
        cls,
        segments: List[Dict[str, Any]],
        form_context: Optional[Dict[str, Any]] = None,
        separator: str = "",
        field_labels: Optional[Dict[str, str]] = None,
    ) -> SegmentResolveResult:
        """预览编码（流水号用占位符）"""
        resolved = cls.resolve_segments(
            segments,
            form_context=form_context,
            separator=separator,
            field_labels=field_labels,
            include_serial_placeholder=True,
            serial_placeholder="001",
        )
        if resolved.serial_segment and resolved.serial_index is not None:
            seq_length = resolved.serial_segment.get("seqLength") or 4
            placeholder = str(1).zfill(seq_length)
            if 0 <= resolved.serial_index < len(resolved.parts):
                resolved.parts[resolved.serial_index] = placeholder
                resolved.segment_values[resolved.serial_index] = placeholder
        resolved.parts = [p for p in resolved.parts if p != "???"]
        return resolved

    @classmethod
    async def get_reserved_set(
        cls,
        db: AsyncSession,
        form_code: str,
        field_code: str,
        composition_key: str,
    ) -> Set[int]:
        """获取某组成下所有预留号"""
        stmt = select(CodeReservedNumber).where(
            and_(
                CodeReservedNumber.form_code == form_code,
                CodeReservedNumber.field_code == field_code,
                CodeReservedNumber.composition_key == composition_key,
                CodeReservedNumber.is_deleted == False,
            )
        )
        rows = (await db.execute(stmt)).scalars().all()
        reserved: Set[int] = set()
        for row in rows:
            reserved.update(cls.parse_reserved_ranges(row.reserved_numbers))
        return reserved

    @classmethod
    async def _get_or_create_v2_sequence(
        cls,
        db: AsyncSession,
        form_code: str,
        field_code: str,
        composition_key: str,
        date_key: str,
    ) -> CodeSequence:
        stmt = (
            select(CodeSequence)
            .where(
                and_(
                    CodeSequence.form_code == form_code,
                    CodeSequence.field_code == field_code,
                    CodeSequence.composition_key == composition_key,
                    CodeSequence.date_key == date_key,
                    CodeSequence.is_deleted == False,
                )
            )
            .with_for_update()
        )
        result = await db.execute(stmt)
        rows = list(result.scalars().all())
        if len(rows) > 1:
            seq = await merge_duplicate_sequences(db, rows)
        elif rows:
            seq = rows[0]
        else:
            seq = None

        if not seq:
            seq = CodeSequence(
                business_type="default",
                prefix="",
                form_code=form_code,
                field_code=field_code,
                composition_key=composition_key,
                date_key=date_key,
                current_seq=0,
            )
            db.add(seq)
            await db.flush()

        return seq

    @classmethod
    async def next_serial(
        cls,
        db: AsyncSession,
        form_code: str,
        field_code: str,
        composition_key: str,
        seq_length: int = 4,
        seq_reset_rule: str = "by_composition",
        reserved_enabled: bool = True,
        max_skip: int = 1000,
    ) -> int:
        """获取下一个可用流水号（跳过预留号）"""
        if seq_reset_rule == "by_composition":
            date_key = ""
        else:
            date_key = cls.get_date_key(seq_reset_rule)

        seq = await cls._get_or_create_v2_sequence(
            db, form_code, field_code, composition_key, date_key
        )

        reserved: Set[int] = set()
        if reserved_enabled:
            reserved = await cls.get_reserved_set(
                db, form_code, field_code, composition_key
            )

        candidate = seq.current_seq
        skipped = 0
        while skipped < max_skip:
            candidate += 1
            if candidate not in reserved:
                seq.current_seq = candidate
                await db.flush()
                return candidate
            skipped += 1

        raise ValueError("无法分配流水号：预留号过多")

    @classmethod
    async def generate(
        cls,
        db: AsyncSession,
        segments: List[Dict[str, Any]],
        form_code: str,
        field_code: str,
        form_context: Optional[Dict[str, Any]] = None,
        separator: str = "",
        field_labels: Optional[Dict[str, str]] = None,
        reserved_enabled: bool = True,
        consume_serial: bool = True,
    ) -> Dict[str, Any]:
        """生成完整编码"""
        resolved = cls.resolve_segments(
            segments,
            form_context=form_context,
            separator=separator,
            field_labels=field_labels,
        )

        if resolved.incomplete:
            preview = separator.join(resolved.parts)
            return {
                "code": preview,
                "composition_key": resolved.composition_key,
                "incomplete": True,
                "missing_fields": resolved.missing_fields,
                "segment_values": resolved.segment_values,
            }

        if not resolved.serial_segment:
            code = separator.join(resolved.parts)
            return {
                "code": code,
                "composition_key": resolved.composition_key,
                "incomplete": False,
                "segment_values": resolved.segment_values,
            }

        serial_seg = resolved.serial_segment
        seq_length = serial_seg.get("seqLength") or 4
        seq_reset_rule = serial_seg.get("seqResetRule") or "by_composition"

        if consume_serial:
            next_num = await cls.next_serial(
                db,
                form_code=form_code,
                field_code=field_code,
                composition_key=resolved.composition_key,
                seq_length=seq_length,
                seq_reset_rule=seq_reset_rule,
                reserved_enabled=reserved_enabled,
            )
            await db.commit()
        else:
            seq = await cls._peek_current_seq(
                db,
                form_code,
                field_code,
                resolved.composition_key,
                seq_reset_rule,
            )
            next_num = seq + 1

        seq_str = str(next_num).zfill(seq_length)
        parts = list(resolved.parts)
        segment_values = list(resolved.segment_values)
        insert_at = resolved.serial_index if resolved.serial_index is not None else len(parts)
        parts.insert(insert_at, seq_str)
        segment_values.insert(insert_at, seq_str)
        code = separator.join(parts)

        return {
            "code": code,
            "composition_key": resolved.composition_key,
            "incomplete": False,
            "current_seq": next_num,
            "next_seq": next_num + 1,
            "segment_values": segment_values,
        }

    @classmethod
    async def _peek_current_seq(
        cls,
        db: AsyncSession,
        form_code: str,
        field_code: str,
        composition_key: str,
        seq_reset_rule: str,
    ) -> int:
        if seq_reset_rule == "by_composition":
            date_key = ""
        else:
            date_key = cls.get_date_key(seq_reset_rule)

        stmt = select(CodeSequence).where(
            and_(
                CodeSequence.form_code == form_code,
                CodeSequence.field_code == field_code,
                CodeSequence.composition_key == composition_key,
                CodeSequence.date_key == date_key,
                CodeSequence.is_deleted == False,
            )
        )
        result = await db.execute(stmt)
        rows = list(result.scalars().all())
        if not rows:
            return 0
        if len(rows) > 1:
            seq = pick_canonical_sequence(rows)
            return seq.current_seq if seq else 0
        return rows[0].current_seq or 0

    @classmethod
    async def get_current_seq_info(
        cls,
        db: AsyncSession,
        segments: List[Dict[str, Any]],
        form_code: str,
        field_code: str,
        form_context: Optional[Dict[str, Any]] = None,
        separator: str = "",
        field_labels: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        """查询当前组成下的下一流水号"""
        resolved = cls.resolve_segments(
            segments,
            form_context=form_context,
            separator=separator,
            field_labels=field_labels,
        )

        if resolved.incomplete or not resolved.serial_segment:
            return {
                "incomplete": True,
                "missing_fields": resolved.missing_fields,
                "composition_key": resolved.composition_key,
                "current_seq": None,
                "next_seq": None,
            }

        serial_seg = resolved.serial_segment
        seq_reset_rule = serial_seg.get("seqResetRule") or "by_composition"
        current = await cls._peek_current_seq(
            db,
            form_code,
            field_code,
            resolved.composition_key,
            seq_reset_rule,
        )
        return {
            "incomplete": False,
            "composition_key": resolved.composition_key,
            "current_seq": current,
            "next_seq": current + 1,
        }
