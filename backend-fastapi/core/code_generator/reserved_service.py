#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
编码预留号服务
"""
from typing import List, Optional

from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from core.code_generator.model import CodeReservedNumber
from core.code_generator.schema import CodeReservedCreate, CodeReservedUpdate
from core.code_generator.segment_engine import SegmentCodeEngine


class CodeReservedService:
    @staticmethod
    async def list_reserved(
        db: AsyncSession,
        form_code: str,
        field_code: str,
        composition_key: Optional[str] = None,
    ) -> List[CodeReservedNumber]:
        conditions = [
            CodeReservedNumber.form_code == form_code,
            CodeReservedNumber.field_code == field_code,
            CodeReservedNumber.is_deleted == False,
        ]
        if composition_key is not None:
            conditions.append(CodeReservedNumber.composition_key == composition_key)

        stmt = (
            select(CodeReservedNumber)
            .where(and_(*conditions))
            .order_by(CodeReservedNumber.sys_create_datetime.desc())
        )
        return list((await db.execute(stmt)).scalars().all())

    @staticmethod
    async def create_reserved(
        db: AsyncSession,
        data: CodeReservedCreate,
    ) -> CodeReservedNumber:
        if not SegmentCodeEngine.validate_reserved_format(data.reserved_numbers):
            raise ValueError("预留流水号格式无效，示例: 5,6-10,23")

        row = CodeReservedNumber(
            form_code=data.form_code,
            field_code=data.field_code,
            composition_key=data.composition_key,
            reserved_numbers=data.reserved_numbers.strip(),
            description=data.description or "",
        )
        db.add(row)
        await db.commit()
        await db.refresh(row)
        return row

    @staticmethod
    async def update_reserved(
        db: AsyncSession,
        reserved_id: str,
        data: CodeReservedUpdate,
    ) -> CodeReservedNumber:
        stmt = select(CodeReservedNumber).where(
            and_(
                CodeReservedNumber.id == reserved_id,
                CodeReservedNumber.is_deleted == False,
            )
        )
        row = (await db.execute(stmt)).scalar_one_or_none()
        if not row:
            raise ValueError("预留编号记录不存在")

        if data.reserved_numbers is not None:
            if not SegmentCodeEngine.validate_reserved_format(data.reserved_numbers):
                raise ValueError("预留流水号格式无效，示例: 5,6-10,23")
            row.reserved_numbers = data.reserved_numbers.strip()
        if data.description is not None:
            row.description = data.description

        await db.commit()
        await db.refresh(row)
        return row

    @staticmethod
    async def delete_reserved(db: AsyncSession, reserved_id: str) -> None:
        stmt = select(CodeReservedNumber).where(
            and_(
                CodeReservedNumber.id == reserved_id,
                CodeReservedNumber.is_deleted == False,
            )
        )
        row = (await db.execute(stmt)).scalar_one_or_none()
        if not row:
            raise ValueError("预留编号记录不存在")
        row.is_deleted = True
        await db.commit()
