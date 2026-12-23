"""ZIP 文档解析（递归委托 document 链）"""
import io
import logging
import traceback
import zipfile
from typing import Callable, List, Optional

from ai_platform.knowledge.parsing.base import BaseDocumentHandler, match_file_ext
from ai_platform.knowledge.parsing.common import MAX_ZIP_DEPTH, MAX_ZIP_ENTRY_BYTES
from ai_platform.knowledge.parsing.types import ParseFile, ParsedDocument

logger = logging.getLogger(__name__)

SUPPORTED_IN_ZIP = {
    '.html', '.htm', '.docx', '.pdf', '.xlsx', '.xls', '.csv',
    '.md', '.txt', '.log', '.pptx', '.zip',
}


class ZipHandler(BaseDocumentHandler):
    def __init__(self, parse_inner):
        self._parse_inner = parse_inner

    def support(self, file: ParseFile, get_buffer: Callable) -> bool:
        return match_file_ext(file, '.zip')

    async def handle(
        self,
        file,
        get_buffer,
        *,
        limit=4096,
        with_filter=False,
        save_image=None,
        zip_depth: int = 0,
        patterns=None,
    ) -> List[ParsedDocument]:
        buffer = get_buffer(file)
        documents: List[ParsedDocument] = []
        try:
            with zipfile.ZipFile(io.BytesIO(buffer)) as zf:
                for info in zf.infolist():
                    if info.is_dir():
                        continue
                    if info.file_size > MAX_ZIP_ENTRY_BYTES:
                        logger.warning(f'ZIP 条目过大，跳过: {info.filename}')
                        continue
                    inner_name = info.filename
                    ext = '.' + inner_name.rsplit('.', 1)[-1].lower() if '.' in inner_name else ''
                    if ext not in SUPPORTED_IN_ZIP:
                        continue
                    if ext == '.zip' and zip_depth >= MAX_ZIP_DEPTH:
                        logger.warning(f'ZIP 嵌套深度超限，跳过: {inner_name}')
                        continue
                    inner_buffer = zf.read(info)
                    if len(inner_buffer) > MAX_ZIP_ENTRY_BYTES:
                        logger.warning(f'ZIP 解压后过大，跳过: {inner_name}')
                        continue
                    inner_file = ParseFile(name=inner_name, buffer=inner_buffer, file_ext=ext)
                    next_depth = zip_depth + 1 if ext == '.zip' else zip_depth
                    inner_docs = await self._parse_inner(
                        inner_file,
                        limit=limit,
                        with_filter=with_filter,
                        save_image=save_image,
                        zip_depth=next_depth,
                        patterns=patterns,
                    )
                    documents.extend(inner_docs)
            return documents or [ParsedDocument(name=file.name, paragraphs=[])]
        except Exception as e:
            logger.error(f'ZIP 解析失败 {file.name}: {e}\n{traceback.format_exc()}')
            return [ParsedDocument(name=file.name, paragraphs=[])]
