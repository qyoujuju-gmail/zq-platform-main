"""
Handler 注册与分发
"""
import logging
from typing import List, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from .buffer import make_get_buffer
from .handlers.document.csv import CsvHandler
from .handlers.document.docx import DocxHandler
from .handlers.document.html import HtmlHandler
from .handlers.document.pdf import PdfHandler
from .handlers.document.pptx import PptxHandler
from .handlers.document.text import TextHandler
from .handlers.document.xls import XlsHandler
from .handlers.document.xlsx import XlsxHandler
from .handlers.document.zip import ZipHandler
from .handlers.qa.csv import CsvQaHandler
from .handlers.qa.xls import XlsQaHandler
from .handlers.qa.xlsx import XlsxQaHandler
from .handlers.qa.zip import ZipQaHandler
from .handlers.table.csv import CsvTableHandler
from .handlers.table.xls import XlsTableHandler
from .handlers.table.xlsx import XlsxTableHandler
from .image_store import EmbeddedImageStore
from .types import ImportMode, ParseFile, ParsedDocument

logger = logging.getLogger(__name__)


class ParseRegistry:
    def __init__(self, db: AsyncSession):
        self._db = db
        self._text = TextHandler()
        self._document_handlers = [
            HtmlHandler(),
            DocxHandler(),
            PdfHandler(),
            XlsxHandler(),
            XlsHandler(),
            CsvHandler(),
            PptxHandler(),
        ]
        self._zip = ZipHandler(self._parse_document_inner)
        self._document_handlers.append(self._zip)
        self._document_handlers.append(self._text)

        self._qa_handlers = [
            CsvQaHandler(),
            XlsQaHandler(),
            XlsxQaHandler(),
            ZipQaHandler(self._parse_qa_inner),
        ]
        self._table_handlers = [
            CsvTableHandler(),
            XlsTableHandler(),
            XlsxTableHandler(),
        ]

    async def _parse_document_inner(
        self,
        file: ParseFile,
        *,
        limit: int,
        with_filter: bool,
        save_image,
        zip_depth: int = 0,
        patterns: Optional[List[str]] = None,
    ) -> List[ParsedDocument]:
        get_buffer = make_get_buffer(file.buffer)
        for handler in self._document_handlers:
            if handler.support(file, get_buffer):
                kwargs = dict(
                    limit=limit, with_filter=with_filter, save_image=save_image,
                    patterns=patterns,
                )
                if isinstance(handler, ZipHandler):
                    kwargs['zip_depth'] = zip_depth
                return await handler.handle(file, get_buffer, **kwargs)
        return await self._text.handle(
            file, get_buffer, limit=limit, with_filter=with_filter, save_image=save_image,
            patterns=patterns,
        )

    async def _parse_qa_inner(
        self, file: ParseFile, save_image=None, zip_depth: int = 0,
    ) -> List[ParsedDocument]:
        get_buffer = make_get_buffer(file.buffer)
        for handler in self._qa_handlers:
            if handler.support(file, get_buffer):
                kwargs = {}
                if save_image:
                    kwargs['save_image'] = save_image
                if isinstance(handler, ZipQaHandler):
                    kwargs['zip_depth'] = zip_depth
                return await handler.handle(file, get_buffer, **kwargs)
        return []

    async def parse_document(
        self,
        file: ParseFile,
        *,
        limit: int = 4096,
        with_filter: bool = False,
        image_store: Optional[EmbeddedImageStore] = None,
        patterns: Optional[List[str]] = None,
    ) -> tuple[List[ParsedDocument], str]:
        get_buffer = make_get_buffer(file.buffer)
        save_image = image_store.save_images if image_store else None
        for handler in self._document_handlers:
            if handler.support(file, get_buffer):
                docs = await handler.handle(
                    file, get_buffer, limit=limit, with_filter=with_filter, save_image=save_image,
                    patterns=patterns,
                )
                return docs, handler.__class__.__name__
        docs = await self._text.handle(
            file, get_buffer, limit=limit, with_filter=with_filter, save_image=save_image,
            patterns=patterns,
        )
        return docs, 'TextHandler'

    async def parse_qa(
        self,
        file: ParseFile,
        image_store: Optional[EmbeddedImageStore] = None,
    ) -> tuple[List[ParsedDocument], str]:
        get_buffer = make_get_buffer(file.buffer)
        save_image = image_store.save_images if image_store else None
        for handler in self._qa_handlers:
            if handler.support(file, get_buffer):
                return await handler.handle(file, get_buffer, save_image=save_image), handler.__class__.__name__
        raise ValueError(f'不支持的 QA 导入格式: {file.name}')

    async def parse_table(
        self,
        file: ParseFile,
        image_store: Optional[EmbeddedImageStore] = None,
    ) -> tuple[List[ParsedDocument], str]:
        get_buffer = make_get_buffer(file.buffer)
        save_image = image_store.save_images if image_store else None
        for handler in self._table_handlers:
            if handler.support(file, get_buffer):
                return await handler.handle(file, get_buffer, save_image=save_image), handler.__class__.__name__
        raise ValueError(f'不支持的 Table 导入格式: {file.name}')
