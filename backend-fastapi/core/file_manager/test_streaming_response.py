#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""streaming_response 单元测试"""
import pytest
from fastapi import HTTPException

from core.file_manager.streaming_response import (
    build_content_disposition,
    parse_byte_range,
)


def test_parse_byte_range_full_suffix():
    assert parse_byte_range("bytes=0-99", 1000) == (0, 99)
    assert parse_byte_range("bytes=100-", 1000) == (100, 999)
    assert parse_byte_range("bytes=-200", 1000) == (800, 999)


def test_parse_byte_range_clamp_end():
    assert parse_byte_range("bytes=0-9999", 100) == (0, 99)


def test_parse_byte_range_unsatisfiable():
    with pytest.raises(HTTPException) as exc:
        parse_byte_range("bytes=500-600", 100)
    assert exc.value.status_code == 416


def test_parse_byte_range_empty_file_skips():
    # size=0 时不抛 416，由 serve_file_streaming 统一返回空 200
    assert parse_byte_range("bytes=0-0", 0) is None
    assert parse_byte_range("bytes=0-", 0) is None


def test_parse_byte_range_invalid():
    assert parse_byte_range(None, 100) is None
    assert parse_byte_range("bytes=", 100) is None
    assert parse_byte_range("items=0-1", 100) is None


def test_build_content_disposition_download():
    header = build_content_disposition("报表.xlsx", download=True)
    assert header.startswith("attachment;")
    assert "filename*=UTF-8''" in header
    assert "%E6%8A%A5%E8%A1%A8.xlsx" in header


def test_build_content_disposition_inline():
    header = build_content_disposition("a.png", download=False)
    assert header.startswith("inline;")
