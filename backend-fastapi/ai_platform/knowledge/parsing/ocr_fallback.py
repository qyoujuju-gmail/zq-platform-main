"""
OCR 兜底服务（保留 ZQ qwen-vl-ocr 能力）
"""
import logging
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from .types import ParseFile

logger = logging.getLogger(__name__)

MIN_PDF_TEXT_LEN = 10


class OcrFallbackService:
    def __init__(self, db: AsyncSession):
        self._db = db

    async def ocr_image_bytes(
        self,
        image_bytes: bytes,
        mime_type: str = 'image/png',
        prompt: Optional[str] = None,
    ) -> Optional[str]:
        from core.file_manager.service import FileManagerService
        return await FileManagerService._ocr_from_image_bytes(
            self._db, image_bytes, mime_type, prompt=prompt or
            '请识别并提取图片中的所有文字内容，保持原有格式和结构。',
        )

    async def ocr_pdf(self, pdf_bytes: bytes, filename: str, max_size: int = 10 * 1024 * 1024) -> Optional[str]:
        from core.file_manager.service import FileManagerService
        return await FileManagerService._ocr_pdf_pages(
            self._db, pdf_bytes, filename, max_size=max_size,
        )

    async def try_ocr_file(self, parse_file: ParseFile) -> Optional[str]:
        from core.file_manager.service import FileManagerService
        ext = (parse_file.file_ext or '').lower()
        mime = parse_file.mime_type or ''
        if ext in FileManagerService.IMAGE_EXTENSIONS or mime.startswith('image/'):
            return await self.ocr_image_bytes(parse_file.buffer, mime or 'image/png')
        if ext == '.pdf' or mime == 'application/pdf':
            return await self.ocr_pdf(parse_file.buffer, parse_file.name)
        return None
