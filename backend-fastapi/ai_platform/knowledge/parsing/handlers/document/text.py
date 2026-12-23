"""纯文本/Markdown 解析"""
import logging
import traceback
from typing import Callable, List, Optional

from charset_normalizer import detect

from ai_platform.knowledge.parsing.base import BaseDocumentHandler, handler_result_to_documents
from ai_platform.knowledge.parsing.split_model import get_split_model
from ai_platform.knowledge.parsing.types import ParseFile, ParsedDocument

logger = logging.getLogger(__name__)

BLOCKED_SUFFIXES = [
    '.mp4', '.avi', '.mov', '.mkv', '.mp3', '.wav', '.jpg', '.jpeg', '.png',
    '.gif', '.bmp', '.webp', '.pdf',
]


class TextHandler(BaseDocumentHandler):
    def support(self, file: ParseFile, get_buffer: Callable) -> bool:
        name = file.lower_name
        if name.endswith(('.md', '.txt', '.log', '.markdown')):
            return True
        if any(name.endswith(s) for s in BLOCKED_SUFFIXES):
            return False
        buffer = get_buffer(file)
        result = detect(buffer)
        return (
            result.get('encoding') is not None
            and result.get('confidence') is not None
            and result['encoding'] != 'ascii'
            and result['confidence'] > 0.5
        )

    async def handle(self, file, get_buffer, *, limit=4096, with_filter=False, save_image=None, patterns=None) -> List[ParsedDocument]:
        buffer = get_buffer(file)
        try:
            encoding = detect(buffer)['encoding'] or 'utf-8'
            content = buffer.decode(encoding, errors='ignore')
            split_model = get_split_model(
                file.name, with_filter=with_filter, limit=limit, patterns=patterns, prefer_md=True,
            )
            return handler_result_to_documents({'name': file.name, 'content': split_model.parse(content)}, file.name)
        except Exception as e:
            logger.error(f'文本解析失败 {file.name}: {e}\n{traceback.format_exc()}')
            return [ParsedDocument(name=file.name, paragraphs=[])]
