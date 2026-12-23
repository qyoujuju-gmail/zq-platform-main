"""
文件字节缓存
"""
from typing import Callable

from .types import ParseFile


class FileBuffer:
    """对齐  FileBufferHandle，避免重复读取"""

    def __init__(self, buffer: bytes):
        self._buffer = buffer

    def get_buffer(self, _file: ParseFile = None) -> bytes:
        return self._buffer


def make_get_buffer(buffer: bytes) -> Callable:
    fb = FileBuffer(buffer)
    return fb.get_buffer
