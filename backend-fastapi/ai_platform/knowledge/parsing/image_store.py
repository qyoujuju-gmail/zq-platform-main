"""
内嵌图片存储（对齐  save_image）
"""
import logging
from dataclasses import dataclass
from typing import Callable, List, Optional

from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)


@dataclass
class ImageBlob:
    """待存储的图片"""
    file_name: str
    content: bytes
    mime_type: str = 'image/png'


class EmbeddedImageStore:
    """将内嵌图片写入 FileManager 并生成 Markdown 引用"""

    def __init__(self, db: AsyncSession):
        self._db = db
        self.saved_file_ids: List[str] = []
        self._id_map: dict = {}

    def make_get_image_id(self) -> Callable:
        import uuid
        def get_image_id(key):
            if key not in self._id_map:
                self._id_map[key] = str(uuid.uuid4())
            return self._id_map[key]
        return get_image_id

    async def save_images(self, images: List[ImageBlob]) -> List[str]:
        if not images:
            return []
        from core.file_manager.service import FileManagerService
        saved: List[str] = []
        for img in images:
            try:
                record = await FileManagerService.upload_file(
                    self._db,
                    file_content=img.content,
                    filename=img.file_name or 'embedded.png',
                    file_size=len(img.content),
                    source='ai_platform',
                )
                file_id = str(record.id)
                self.saved_file_ids.append(file_id)
                saved.append(file_id)
            except Exception as e:
                logger.warning(f'保存内嵌图片失败 {img.file_name}: {e}')
        return saved

    def image_markdown(self, file_id: str, alt: str = 'image') -> str:
        """生成段落内图片引用（使用 file_id 占位，检索时保留上下文）"""
        return f'![{alt}](file:{file_id})'

    async def save_and_ref(self, images: List[ImageBlob]) -> List[str]:
        await self.save_images(images)
        refs = []
        for i, fid in enumerate(self.saved_file_ids[-len(images):]):
            alt = images[i].file_name if i < len(images) else 'image'
            refs.append(self.image_markdown(fid, alt))
        return refs
