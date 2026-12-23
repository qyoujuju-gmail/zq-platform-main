"""PPTX 文档解析（ZQ 扩展， 不支持）"""
import io
import logging
import traceback
from typing import Callable, List, Optional

from ai_platform.knowledge.parsing.base import BaseDocumentHandler, handler_result_to_documents, match_file_ext
from ai_platform.knowledge.parsing.split_model import get_split_model
from ai_platform.knowledge.parsing.types import ParseFile, ParsedDocument

logger = logging.getLogger(__name__)


class PptxHandler(BaseDocumentHandler):
    def support(self, file: ParseFile, get_buffer: Callable) -> bool:
        return match_file_ext(file, '.pptx')

    async def handle(self, file, get_buffer, *, limit=4096, with_filter=False, save_image=None, patterns=None) -> List[ParsedDocument]:
        buffer = get_buffer(file)
        try:
            from pptx import Presentation
            prs = Presentation(io.BytesIO(buffer))
            parts = []
            for slide_num, slide in enumerate(prs.slides, 1):
                slide_text = f'## 幻灯片 {slide_num}\n'
                for shape in slide.shapes:
                    if hasattr(shape, 'text') and shape.text:
                        slide_text += shape.text + '\n'
                parts.append(slide_text)
            content = '\n'.join(parts)
            split_model = get_split_model(file.name, with_filter=with_filter, limit=limit, patterns=patterns)
            return handler_result_to_documents({'name': file.name, 'content': split_model.parse(content)}, file.name)
        except Exception as e:
            logger.error(f'PPTX 解析失败 {file.name}: {e}\n{traceback.format_exc()}')
            return [ParsedDocument(name=file.name, paragraphs=[])]
