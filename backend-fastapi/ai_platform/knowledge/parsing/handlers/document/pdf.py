"""PDF 文档解析（参考  pdf_split_handle.py）"""
import io
import logging
import re
import traceback
from collections import Counter
from typing import Callable, List, Optional

from pypdf import PdfReader

from ai_platform.knowledge.parsing.base import BaseDocumentHandler, handler_result_to_documents, match_file_ext
from ai_platform.knowledge.parsing.ocr_fallback import MIN_PDF_TEXT_LEN
from ai_platform.knowledge.parsing.split_model import get_split_model, smart_split_paragraph
from ai_platform.knowledge.parsing.types import ParseFile, ParsedDocument

logger = logging.getLogger(__name__)


class PdfHandler(BaseDocumentHandler):
    def support(self, file: ParseFile, get_buffer: Callable) -> bool:
        return match_file_ext(file, '.pdf')

    async def handle(self, file, get_buffer, *, limit=4096, with_filter=False, save_image=None, patterns=None) -> List[ParsedDocument]:
        buffer = get_buffer(file)
        try:
            reader = PdfReader(io.BytesIO(buffer))
            toc_result = self._handle_toc(reader, limit)
            if toc_result:
                return handler_result_to_documents({'name': file.name, 'content': toc_result}, file.name)
            content = self._handle_pdf_content(reader)
            if len(content.strip()) < MIN_PDF_TEXT_LEN:
                return [ParsedDocument(name=file.name, paragraphs=[], markdown_text='')]
            split_model = get_split_model(
                file.name, with_filter=with_filter, limit=limit, patterns=patterns, prefer_md=True,
            )
            return handler_result_to_documents({'name': file.name, 'content': split_model.parse(content)}, file.name)
        except Exception as e:
            logger.error(f'PDF 解析失败 {file.name}: {e}\n{traceback.format_exc()}')
            return [ParsedDocument(name=file.name, paragraphs=[])]

    def _extract_page_text(self, page) -> str:
        return (page.extract_text() or '').replace('\0', '')

    def _handle_chapter_title(self, title: str) -> str:
        return re.sub(r'[\d\.\s]+', '', title).strip()

    def _get_toc(self, doc):
        try:
            outline = doc.outline
        except Exception:
            return []
        toc = []
        self._collect_toc(doc, outline or [], 1, toc)
        return toc

    def _collect_toc(self, doc, outline, level, toc):
        for item in outline or []:
            if isinstance(item, list):
                self._collect_toc(doc, item, level + 1, toc)
                continue
            page_number = None
            try:
                if hasattr(item, 'page') and item.page is not None:
                    page_number = doc.get_page_number(item.page)
            except Exception:
                pass
            if page_number is None:
                continue
            title = getattr(item, 'title', None) or str(item)
            toc.append((level, str(title).replace('\0', ''), page_number))

    def _handle_toc(self, doc, limit):
        toc = self._get_toc(doc)
        if not toc:
            return None
        chapters = []
        for i, (_level, title, start_page) in enumerate(toc):
            end_page = (toc[i + 1][2] - 1) if i + 1 < len(toc) else len(doc.pages) - 1
            end_page = max(start_page, end_page)
            clean_title = self._handle_chapter_title(title)
            chapter_text = ''
            for page_num in range(start_page, end_page + 1):
                text = self._extract_page_text(doc.pages[page_num])
                text = re.sub(r'(?<!。)\n+', '', text)
                idx = text.find(clean_title)
                if idx > -1:
                    text = text[idx + len(clean_title):]
                if i + 1 < len(toc):
                    next_title = self._handle_chapter_title(toc[i + 1][1])
                    idx = text.find(next_title)
                    if idx > -1:
                        text = text[:idx]
                chapter_text += text
            chapter_text = chapter_text.replace('\0', '')
            real_title = title[:256]
            if 0 < limit < len(chapter_text):
                for part in smart_split_paragraph(chapter_text, limit):
                    chapters.append({'title': real_title, 'content': part})
            else:
                chapters.append({'title': real_title, 'content': chapter_text})
        return chapters

    def _extract_page_lines(self, page):
        lines = []
        current_text, current_sizes = [], []

        def flush_line():
            text = ''.join(current_text).strip()
            if text:
                font_size = current_sizes[0] if current_sizes else 0
                lines.append((text, font_size))
            current_text.clear()
            current_sizes.clear()

        def visitor_text(text, cm, tm, font_dict, font_size):
            if text is None:
                return
            parts = text.replace('\r\n', '\n').replace('\r', '\n').split('\n')
            for idx, part in enumerate(parts):
                current_text.append(part)
                if part.strip() and font_size:
                    current_sizes.append(float(font_size))
                if idx < len(parts) - 1:
                    flush_line()

        try:
            page.extract_text(visitor_text=visitor_text)
        except Exception:
            text = self._extract_page_text(page)
            return [(line.strip(), 0) for line in text.splitlines() if line.strip()]
        flush_line()
        if lines:
            return lines
        text = self._extract_page_text(page)
        return [(line.strip(), 0) for line in text.splitlines() if line.strip()]

    def _handle_pdf_content(self, doc) -> str:
        font_sizes = []
        page_lines = []
        for page in doc.pages:
            lines = self._extract_page_lines(page)
            page_lines.append(lines)
            for _text, fs in lines:
                if _text and fs > 0:
                    font_sizes.append(fs)
        body_font = Counter(font_sizes).most_common(1)[0][0] if font_sizes else 12
        content = ''
        for page_num, page in enumerate(doc.pages):
            for text, font_size in page_lines[page_num]:
                if not text:
                    continue
                diff = font_size - body_font
                if diff > 2:
                    content += f'## {text}\n\n'
                elif diff > 0.5:
                    content += f'### {text}\n\n'
                else:
                    content += f'{text}\n'
            try:
                for image_index in range(len(page.images)):
                    content += f'![image](image_{page_num}_{image_index})\n\n'
            except Exception:
                pass
        return content.replace('\0', '')
