"""
文档解析统一服务
"""
import logging
import os
from typing import List, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from core.file_manager.service import FileManagerService

from .ocr_fallback import MIN_PDF_TEXT_LEN, OcrFallbackService
from .registry import ParseRegistry
from .image_store import EmbeddedImageStore
from .split_model import paragraphs_from_split
from .types import ImportMode, ParagraphDraft, ParseFile, ParseResult, ParsedDocument

logger = logging.getLogger(__name__)

DEFAULT_MAX_TEXT_SIZE = 10 * 1024 * 1024


class DocumentParseService:
    def __init__(self, db: AsyncSession):
        self._db = db
        self._registry = ParseRegistry(db)
        self._ocr = OcrFallbackService(db)

    async def parse_file_by_id(
        self,
        file_id: str,
        *,
        import_mode: ImportMode = ImportMode.DOCUMENT,
        limit: int = 4096,
        with_filter: bool = False,
        enable_ocr: bool = True,
        paragraph_size: Optional[int] = None,
        patterns: Optional[List[str]] = None,
    ) -> ParseResult:
        file_obj = await FileManagerService.get_by_id(self._db, file_id)
        if not file_obj or file_obj.type != 'file':
            raise ValueError('文件不存在')
        content = await FileManagerService.get_file_content(self._db, file_id)
        if not content:
            raise ValueError('无法读取文件内容')
        parse_file = ParseFile(
            name=file_obj.name,
            buffer=content,
            file_ext=(file_obj.file_ext or '').lower(),
            mime_type=file_obj.mime_type or '',
        )
        return await self.parse_bytes(
            parse_file,
            import_mode=import_mode,
            limit=limit or paragraph_size or 4096,
            with_filter=with_filter,
            enable_ocr=enable_ocr,
            patterns=patterns,
        )

    async def parse_bytes(
        self,
        parse_file: ParseFile,
        *,
        import_mode: ImportMode = ImportMode.DOCUMENT,
        limit: int = 4096,
        with_filter: bool = False,
        enable_ocr: bool = True,
        patterns: Optional[List[str]] = None,
    ) -> ParseResult:
        image_store = EmbeddedImageStore(self._db)
        parser_used = ''
        ocr_used = False

        if import_mode == ImportMode.QA:
            documents, parser_used = await self._registry.parse_qa(parse_file, image_store)
        elif import_mode == ImportMode.TABLE:
            documents, parser_used = await self._registry.parse_table(parse_file, image_store)
        elif import_mode == ImportMode.WEB:
            documents = [ParsedDocument(
                name=parse_file.name,
                paragraphs=[
                    ParagraphDraft(content=parse_file.buffer.decode('utf-8', errors='ignore')),
                ],
            )]
            parser_used = 'WebHandler'
        else:
            documents, parser_used = await self._registry.parse_document(
                parse_file, limit=limit, with_filter=with_filter, image_store=image_store,
                patterns=patterns,
            )

        result = ParseResult(
            documents=documents,
            images=image_store.saved_file_ids,
            parser_used=parser_used,
        )

        if enable_ocr and (result.is_empty or self._needs_ocr(parse_file, result)):
            ocr_text = await self._ocr.try_ocr_file(parse_file)
            if ocr_text and ocr_text.strip():
                ocr_used = True
                paragraphs = paragraphs_from_split(
                    ocr_text, parse_file.name, limit=limit, with_filter=with_filter, patterns=patterns,
                )
                result.documents = [ParsedDocument(
                    name=parse_file.name,
                    paragraphs=[
                        ParagraphDraft(title=p.get('title', ''), content=p.get('content', ''))
                        for p in paragraphs
                    ],
                )]
                result.parser_used = f'{parser_used}+OcrFallback'

        result.ocr_used = ocr_used
        return result

    def _needs_ocr(self, parse_file: ParseFile, result: ParseResult) -> bool:
        ext = (parse_file.file_ext or os.path.splitext(parse_file.name)[1]).lower()
        if ext in FileManagerService.IMAGE_EXTENSIONS:
            return True
        if ext == '.pdf':
            text = result.primary_markdown()
            return len(text.strip()) < MIN_PDF_TEXT_LEN
        return False

    async def parse_web_content(
        self,
        html_content: str,
        *,
        name: str = 'web.md',
        source_url: str = '',
        selector: str = '',
        limit: int = 4096,
    ) -> ParseResult:
        from bs4 import BeautifulSoup
        from markdownify import markdownify
        soup = BeautifulSoup(html_content, 'html.parser')
        if selector:
            selected = soup.select_one(selector)
            if selected:
                soup = selected
        md = markdownify(str(soup), heading_style='ATX')
        paragraphs = paragraphs_from_split(md, name, limit=limit)
        return ParseResult(
            documents=[ParsedDocument(
                name=name,
                paragraphs=[
                    ParagraphDraft(title=p.get('title', ''), content=p.get('content', ''))
                    for p in paragraphs
                ],
                source_meta={'source_url': source_url, 'selector': selector},
            )],
            parser_used='WebCrawler',
        )
