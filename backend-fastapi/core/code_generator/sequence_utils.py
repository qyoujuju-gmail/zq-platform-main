#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""编码序号查询与重复记录合并"""
from __future__ import annotations

from typing import List, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from core.code_generator.model import CodeSequence


def pick_canonical_sequence(rows: List[CodeSequence]) -> Optional[CodeSequence]:
    """从多条序号记录中选出权威记录，并将 current_seq 合并为最大值。"""
    if not rows:
        return None
    if len(rows) == 1:
        return rows[0]

    canonical = max(
        rows,
        key=lambda row: (row.current_seq or 0, row.sys_update_datetime or row.sys_create_datetime or "", row.id or ""),
    )
    canonical.current_seq = max((row.current_seq or 0) for row in rows)
    return canonical


async def merge_duplicate_sequences(
    db: AsyncSession,
    rows: List[CodeSequence],
) -> Optional[CodeSequence]:
    """合并重复序号记录：保留一条，其余软删除。"""
    canonical = pick_canonical_sequence(rows)
    if not canonical or len(rows) <= 1:
        return canonical

    for row in rows:
        if row.id != canonical.id:
            row.is_deleted = True
    await db.flush()
    return canonical
