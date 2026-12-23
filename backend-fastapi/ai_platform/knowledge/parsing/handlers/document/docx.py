"""DOCX 文档解析（参考  doc_split_handle.py）"""
import io
import logging
import traceback
import uuid
from functools import reduce
from typing import Callable, List, Optional

from docx import Document
from docx.document import Document as DocumentClass
from docx.oxml import ns
from docx.table import Table
from docx.text.paragraph import Paragraph
from docx.parts.image import ImagePart

from ai_platform.knowledge.parsing.base import BaseDocumentHandler, handler_result_to_documents, match_file_ext
from ai_platform.knowledge.parsing.image_store import ImageBlob
from ai_platform.knowledge.parsing.split_model import get_split_model
from ai_platform.knowledge.parsing.types import ParseFile, ParsedDocument

logger = logging.getLogger(__name__)

old_docx_nsmap = {'v': 'urn:schemas-microsoft-com:vml'}
combine_nsmap = {**ns.nsmap, **old_docx_nsmap}

TITLE_FONT_LIST = [[36, 100], [26, 36], [24, 26], [22, 24], [18, 22], [16, 18]]


def _get_title_level(paragraph: Paragraph) -> Optional[int]:
    try:
        if paragraph.style and paragraph.style.name:
            psn = paragraph.style.name
            if psn.startswith('Heading') or psn.startswith('TOC 标题') or psn.startswith('标题'):
                return int(psn.replace('Heading ', '').replace('TOC 标题', '').replace('标题', '') or '1')
        if paragraph.runs:
            font_size = paragraph.runs[0].font.size
            if font_size:
                pt = font_size.pt
                if pt >= 16:
                    for idx, (lo, hi) in enumerate(TITLE_FONT_LIST):
                        if lo <= pt < hi and any(r.font.bold for r in paragraph.runs):
                            return idx + 1
    except Exception:
        pass
    return None


class DocxHandler(BaseDocumentHandler):
    def support(self, file: ParseFile, get_buffer: Callable) -> bool:
        return match_file_ext(file, '.docx')

    async def handle(self, file, get_buffer, *, limit=4096, with_filter=False, save_image=None, patterns=None) -> List[ParsedDocument]:
        buffer = get_buffer(file)
        image_list: List[ImageBlob] = []
        image_map = {}
        image_key_order: List[str] = []

        def get_image_id(img_id):
            if img_id not in image_map:
                image_map[img_id] = str(uuid.uuid4())
            return image_map[img_id]

        def image_to_md(image_info, doc: DocumentClass):
            for img_id in image_info['get_image_id_handle'](image_info['image']):
                part = doc.part.related_parts.get(img_id)
                if isinstance(part, ImagePart):
                    uid = get_image_id(img_id)
                    if img_id not in image_key_order:
                        image_key_order.append(img_id)
                        image_list.append(ImageBlob(
                            file_name=part.filename or f'{uid}.png',
                            content=part.blob,
                            mime_type='image/png',
                        ))
                    return f'![{part.filename}](file:pending:{uid})'
            return ''

        def get_images(element, doc):
            images = []
            for xpath, handler in [
                ('.//pic:pic', lambda img: img.xpath('.//a:blip/@r:embed')),
                ('.//w:pict', lambda img: img.xpath('.//v:imagedata/@r:id', namespaces=combine_nsmap)),
            ]:
                try:
                    found = element.xpath(xpath)
                    for item in found or []:
                        images.append({'image': item, 'get_image_id_handle': handler})
                except Exception:
                    pass
            return images

        def para_text(element, doc):
            images = get_images(element, doc)
            if images:
                return ''.join(image_to_md(img, doc) for img in images)
            if hasattr(element, 'text') and element.text:
                return element.text
            return ''

        def paragraph_to_md(paragraph: Paragraph, doc):
            level = _get_title_level(paragraph)
            if level:
                title = '#' * level + ' ' + paragraph.text
                imgs = reduce(lambda a, b: a + b, [get_images(e, doc) for e in paragraph._element], [])
                if imgs:
                    extra = ''.join(image_to_md(i, doc) for i in imgs)
                    return title + '\n' + extra if paragraph.text else extra
                return title
            return ''.join(para_text(e, doc) for e in paragraph._element)

        def table_to_md(table: Table, doc):
            rows = table.rows
            if not rows:
                return ''
            header = '| ' + ' | '.join(
                ''.join(para_text(e, doc) for e in cell._element) for cell in rows[0].cells
            ) + ' |'
            sep = '| ' + ' | '.join(['---'] * len(rows[0].cells)) + ' |'
            body = [
                '| ' + ' | '.join(
                    ''.join(para_text(e, doc) for e in cell._element).replace('\n', '</br>')
                    for cell in row.cells
                ) + ' |'
                for row in rows[1:]
            ]
            return '\n'.join([header, sep, *body])

        try:
            doc = Document(io.BytesIO(buffer))
            parts = []
            for element in doc.element.body:
                tag = str(element.tag)
                if tag.endswith('tbl'):
                    parts.append(table_to_md(Table(element, doc), doc))
                elif tag.endswith('p'):
                    parts.append(paragraph_to_md(Paragraph(element, doc), doc))
            content = '\n'.join(p for p in parts if p)
            if image_list and save_image:
                saved_ids = await save_image(image_list)
                for img_key, file_id in zip(image_key_order, saved_ids):
                    uid = image_map.get(img_key)
                    if uid and file_id:
                        content = content.replace(f'file:pending:{uid}', f'file:{file_id}')
            split_model = get_split_model(
                file.name, with_filter=with_filter, limit=limit, patterns=patterns, prefer_md=True,
            )
            return handler_result_to_documents({'name': file.name, 'content': split_model.parse(content)}, file.name)
        except Exception as e:
            logger.error(f'DOCX 解析失败 {file.name}: {e}\n{traceback.format_exc()}')
            return [ParsedDocument(name=file.name, paragraphs=[])]
