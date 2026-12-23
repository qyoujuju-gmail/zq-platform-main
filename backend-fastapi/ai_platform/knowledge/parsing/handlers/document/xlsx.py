"""XLSX 文档解析"""
import io
import logging
import traceback
from typing import Callable, List, Optional

import openpyxl

from ai_platform.knowledge.parsing.base import BaseDocumentHandler, handler_result_to_documents, match_file_ext
from ai_platform.knowledge.parsing.common import post_cell_image_ref, xlsx_embed_cells_images
from ai_platform.knowledge.parsing.image_store import ImageBlob
from ai_platform.knowledge.parsing.types import ParseFile, ParsedDocument

logger = logging.getLogger(__name__)


def _row_to_md(row, image_dict, ref_fn):
    return '| ' + ' | '.join(
        post_cell_image_ref(str(cell.value if cell is not None else ''), image_dict, ref_fn)
        for cell in row
    ) + ' |\n'


class XlsxHandler(BaseDocumentHandler):
    def support(self, file: ParseFile, get_buffer: Callable) -> bool:
        return match_file_ext(file, '.xlsx')

    async def handle(self, file, get_buffer, *, limit=4096, with_filter=False, save_image=None, patterns=None) -> List[ParsedDocument]:
        buffer = get_buffer(file)
        results = []
        try:
            image_dict = xlsx_embed_cells_images(buffer)
            if image_dict and save_image:
                await save_image(list(image_dict.values()))

            def ref_fn(blob: ImageBlob):
                return f'![{blob.file_name}](embedded)'

            wb = openpyxl.load_workbook(io.BytesIO(buffer), read_only=True, data_only=True)
            for sheet in wb.worksheets:
                rows = list(sheet.iter_rows())
                if not rows:
                    continue
                title_row = rows[0]
                title_md = _row_to_md(title_row, image_dict, ref_fn)
                title_md += '| ' + ' | '.join(['---'] * len(title_row)) + ' |\n'
                paragraphs = []
                chunk = ''
                for row in rows[1:]:
                    row_md = _row_to_md(row, image_dict, ref_fn)
                    if not chunk:
                        chunk = title_md + row_md
                    elif len(chunk) + len(row_md) < limit:
                        chunk += row_md
                    else:
                        paragraphs.append({'title': '', 'content': chunk})
                        chunk = title_md + row_md
                if chunk:
                    paragraphs.append({'title': '', 'content': chunk})
                doc_name = file.name if len(wb.worksheets) == 1 else sheet.title
                results.append({'name': doc_name, 'content': paragraphs})
            wb.close()
            return handler_result_to_documents(results, file.name)
        except Exception as e:
            logger.error(f'XLSX 解析失败 {file.name}: {e}\n{traceback.format_exc()}')
            return [ParsedDocument(name=file.name, paragraphs=[])]
