"""
Excel 解析模板服务
"""
from typing import Any, Dict, List, Optional

from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession

from ai_platform.models.excel_parse_template import ExcelParseTemplate


class ExcelParseTemplateService:
    @classmethod
    async def get_by_id(cls, db: AsyncSession, template_id: str) -> Optional[ExcelParseTemplate]:
        result = await db.execute(
            select(ExcelParseTemplate).where(
                ExcelParseTemplate.id == template_id,
                ExcelParseTemplate.is_deleted == False,
            )
        )
        return result.scalar_one_or_none()

    @classmethod
    async def get_by_code(cls, db: AsyncSession, code: str) -> Optional[ExcelParseTemplate]:
        result = await db.execute(
            select(ExcelParseTemplate).where(
                ExcelParseTemplate.code == code,
                ExcelParseTemplate.is_deleted == False,
            )
        )
        return result.scalar_one_or_none()

    @classmethod
    async def list_templates(
        cls,
        db: AsyncSession,
        name: Optional[str] = None,
        page: int = 1,
        page_size: int = 50,
    ) -> Dict[str, Any]:
        conditions = [ExcelParseTemplate.is_deleted == False]
        if name:
            conditions.append(ExcelParseTemplate.name.ilike(f"%{name}%"))

        count_q = select(func.count()).select_from(ExcelParseTemplate).where(and_(*conditions))
        total = (await db.execute(count_q)).scalar() or 0

        offset = (page - 1) * page_size
        query = (
            select(ExcelParseTemplate)
            .where(and_(*conditions))
            .order_by(ExcelParseTemplate.sys_create_datetime.desc())
            .offset(offset)
            .limit(page_size)
        )
        items = (await db.execute(query)).scalars().all()
        return {"items": items, "total": total, "page": page, "page_size": page_size}

    @classmethod
    async def create(
        cls,
        db: AsyncSession,
        data: Dict[str, Any],
        user_id: Optional[str] = None,
    ) -> ExcelParseTemplate:
        existing = await cls.get_by_code(db, data["code"])
        if existing:
            raise ValueError(f"模板编码已存在: {data['code']}")

        item = ExcelParseTemplate(
            name=data["name"],
            code=data["code"],
            description=data.get("description") or "",
            config=data.get("config") or {},
            sample_file_id=data.get("sample_file_id"),
            sys_creator_id=user_id,
            sys_modifier_id=user_id,
        )
        db.add(item)
        await db.commit()
        await db.refresh(item)
        return item

    @classmethod
    async def update(
        cls,
        db: AsyncSession,
        template_id: str,
        data: Dict[str, Any],
        user_id: Optional[str] = None,
    ) -> Optional[ExcelParseTemplate]:
        item = await cls.get_by_id(db, template_id)
        if not item:
            return None

        if "code" in data and data["code"] != item.code:
            existing = await cls.get_by_code(db, data["code"])
            if existing:
                raise ValueError(f"模板编码已存在: {data['code']}")

        for field in ("name", "code", "description", "config", "sample_file_id"):
            if field in data:
                setattr(item, field, data[field])
        if user_id:
            item.sys_modifier_id = user_id

        await db.commit()
        await db.refresh(item)
        return item

    @classmethod
    async def delete(cls, db: AsyncSession, template_id: str, user_id: Optional[str] = None) -> bool:
        item = await cls.get_by_id(db, template_id)
        if not item:
            return False
        item.is_deleted = True
        if user_id:
            item.sys_modifier_id = user_id
        await db.commit()
        return True
