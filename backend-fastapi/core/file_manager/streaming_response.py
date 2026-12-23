#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
大文件流式响应工具：支持 Range 断点续传，避免整文件读入内存
"""
import os
import re
from typing import Iterator, Optional, Tuple
from urllib.parse import quote

from fastapi import HTTPException, Request
from fastapi.responses import FileResponse, Response, StreamingResponse

from core.file_manager.model import FileManager
from core.file_manager.storage_backends import (
    LocalStorageBackend,
    get_storage_backend,
)

# 流式读取块大小（64KB）
STREAM_CHUNK_SIZE = 64 * 1024

_RANGE_RE = re.compile(r"bytes=(\d*)-(\d*)")


def parse_byte_range(range_header: Optional[str], file_size: int) -> Optional[Tuple[int, int]]:
    """
    解析 Range 头，返回闭区间 [start, end]。
    不支持多段 range；非法时返回 None（由调用方回退为整文件）。
    """
    if not range_header or file_size <= 0:
        return None

    match = _RANGE_RE.fullmatch(range_header.strip())
    if not match:
        return None

    start_s, end_s = match.group(1), match.group(2)
    if start_s == "" and end_s == "":
        return None

    if start_s == "":
        # bytes=-N：最后 N 字节
        suffix = int(end_s)
        if suffix <= 0:
            return None
        start = max(0, file_size - suffix)
        end = file_size - 1
    else:
        start = int(start_s)
        end = int(end_s) if end_s else file_size - 1

    if start >= file_size:
        raise HTTPException(
            status_code=416,
            detail="Requested Range Not Satisfiable",
            headers={"Content-Range": f"bytes */{file_size}"},
        )

    end = min(end, file_size - 1)
    if start > end:
        raise HTTPException(
            status_code=416,
            detail="Requested Range Not Satisfiable",
            headers={"Content-Range": f"bytes */{file_size}"},
        )
    return start, end


def build_content_disposition(filename: str, download: bool) -> str:
    """RFC 5987 文件名，兼容中文"""
    disposition = "attachment" if download else "inline"
    encoded = quote(filename or "download")
    # ASCII fallback 便于旧客户端
    ascii_name = (filename or "download").encode("ascii", "ignore").decode("ascii") or "download"
    ascii_name = ascii_name.replace('"', "")
    return f"{disposition}; filename=\"{ascii_name}\"; filename*=UTF-8''{encoded}"


def _iter_minio_stream(response, close_on_done: bool = True) -> Iterator[bytes]:
    try:
        while True:
            chunk = response.read(STREAM_CHUNK_SIZE)
            if not chunk:
                break
            yield chunk
    finally:
        if close_on_done:
            try:
                response.close()
            except Exception:
                pass
            try:
                response.release_conn()
            except Exception:
                pass


def serve_file_streaming(
    request: Request,
    file_obj: FileManager,
    *,
    download: bool = False,
    extra_headers: Optional[dict] = None,
) -> Response:
    """
    按存储类型流式返回文件，支持 Range。
    本地存储整文件走 FileResponse（Starlette 原生 Range）；
    有 Range 或对象存储时走 StreamingResponse。
    """
    storage = get_storage_backend()
    file_size = int(file_obj.size or 0)
    media_type = file_obj.mime_type or "application/octet-stream"
    disposition = build_content_disposition(file_obj.name, download)
    range_header = request.headers.get("range")

    headers = {
        "Accept-Ranges": "bytes",
        "Content-Disposition": disposition,
        **(extra_headers or {}),
    }

    # ---- 本地存储：FileResponse 原生支持 Range / sendfile ----
    if file_obj.storage_type == "local" or isinstance(storage, LocalStorageBackend):
        if not hasattr(storage, "get_full_path"):
            raise HTTPException(status_code=400, detail="本地存储路径不可用")
        full_path = storage.get_full_path(file_obj.storage_path)
        if not os.path.exists(full_path):
            raise HTTPException(status_code=404, detail="物理文件不存在，请重新上传")

        # 以磁盘实际大小为准，避免 DB size 过期导致 Range 误判
        try:
            file_size = int(os.path.getsize(full_path))
        except OSError:
            file_size = int(file_obj.size or 0)

        # 空文件 + Range（如分享页 bytes=0-0 探测）：Starlette 会 416，改为 200
        if file_size <= 0:
            return Response(
                content=b"",
                status_code=200,
                media_type=media_type,
                headers={
                    **headers,
                    "Content-Length": "0",
                },
            )

        return FileResponse(
            path=full_path,
            media_type=media_type,
            filename=file_obj.name,
            content_disposition_type="attachment" if download else "inline",
            headers={
                k: v
                for k, v in headers.items()
                if k != "Content-Disposition"
            },
        )

    byte_range = parse_byte_range(range_header, file_size) if range_header else None

    # ---- MinIO ----
    if file_obj.storage_type == "minio" and hasattr(storage, "get_file_content"):
        try:
            if byte_range is not None:
                start, end = byte_range
                length = end - start + 1
                file_response = storage.get_file_content(
                    file_obj.storage_path,
                    offset=start,
                    length=length,
                )
                headers["Content-Range"] = f"bytes {start}-{end}/{file_size}"
                headers["Content-Length"] = str(length)
                return StreamingResponse(
                    _iter_minio_stream(file_response),
                    status_code=206,
                    media_type=media_type,
                    headers=headers,
                )

            file_response = storage.get_file_content(file_obj.storage_path)
            if file_size > 0:
                headers["Content-Length"] = str(file_size)
            return StreamingResponse(
                _iter_minio_stream(file_response),
                status_code=200,
                media_type=media_type,
                headers=headers,
            )
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"获取文件失败: {str(e)}")

    # ---- 其他云存储：重定向 ----
    if file_obj.url:
        return Response(status_code=302, headers={"Location": file_obj.url})
    raise HTTPException(status_code=400, detail="不支持的存储类型")
