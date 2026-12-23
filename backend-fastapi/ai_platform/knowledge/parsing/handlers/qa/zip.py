"""QA ZIP 导入"""
import io
import logging
import zipfile
from typing import Callable, List, Optional

from ai_platform.knowledge.parsing.base import BaseQAHandler, match_file_ext
from ai_platform.knowledge.parsing.common import MAX_ZIP_DEPTH, MAX_ZIP_ENTRY_BYTES
from ai_platform.knowledge.parsing.types import ParseFile, ParsedDocument

logger = logging.getLogger(__name__)


class ZipQaHandler(BaseQAHandler):
    def __init__(self, parse_qa_inner):
        self._parse_qa_inner = parse_qa_inner

    def support(self, file: ParseFile, get_buffer: Callable) -> bool:
        return match_file_ext(file, '.zip')

    async def handle(
        self,
        file,
        get_buffer,
        save_image=None,
        zip_depth: int = 0,
    ) -> List[ParsedDocument]:
        buffer = get_buffer(file)
        documents = []
        try:
            with zipfile.ZipFile(io.BytesIO(buffer)) as zf:
                for info in zf.infolist():
                    if info.is_dir():
                        continue
                    if info.file_size > MAX_ZIP_ENTRY_BYTES:
                        continue
                    inner_name = info.filename
                    ext = '.' + inner_name.rsplit('.', 1)[-1].lower() if '.' in inner_name else ''
                    if ext not in {'.csv', '.xlsx', '.xls', '.zip'}:
                        continue
                    if ext == '.zip' and zip_depth >= MAX_ZIP_DEPTH:
                        logger.warning(f'QA ZIP 嵌套深度超限，跳过: {inner_name}')
                        continue
                    inner_buffer = zf.read(info)
                    if len(inner_buffer) > MAX_ZIP_ENTRY_BYTES:
                        continue
                    inner = ParseFile(name=inner_name, buffer=inner_buffer, file_ext=ext)
                    next_depth = zip_depth + 1 if ext == '.zip' else zip_depth
                    documents.extend(
                        await self._parse_qa_inner(inner, save_image=save_image, zip_depth=next_depth)
                    )
            return documents or [ParsedDocument(name=file.name, paragraphs=[])]
        except Exception as e:
            logger.error(f'QA ZIP 解析失败: {e}')
            return [ParsedDocument(name=file.name, paragraphs=[])]
