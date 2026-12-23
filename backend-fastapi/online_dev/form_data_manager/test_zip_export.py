#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""ZIP 附件导出：解析、命名与打包单测"""
from __future__ import annotations

import io
import zipfile

from online_dev.form_data_manager.zip_export import (
    UniqueAttachmentNamer,
    build_export_zip,
    format_attachment_cell,
    parse_stored_file_ids,
)
from online_dev.form_data_manager.zip_import import is_xlsx_bytes, unpack_import_zip


def test_parse_stored_file_ids_variants():
    assert parse_stored_file_ids(None) == []
    assert parse_stored_file_ids("") == []
    assert parse_stored_file_ids(["a", "b"]) == ["a", "b"]
    assert parse_stored_file_ids([{"id": "x"}, {"id": "y"}]) == ["x", "y"]
    assert parse_stored_file_ids('["id1","id2"]') == ["id1", "id2"]
    assert parse_stored_file_ids('[{"id":"abc"},{"id":"def"}]') == ["abc", "def"]
    assert parse_stored_file_ids("['id1', 'id2']") == ["id1", "id2"]
    assert parse_stored_file_ids('{"id":"abc"}') == ["abc"]
    assert parse_stored_file_ids("id1,id2") == ["id1", "id2"]
    assert parse_stored_file_ids("single-id") == ["single-id"]


def test_unique_attachment_namer_dedupe_and_collision():
    namer = UniqueAttachmentNamer()
    assert namer.allocate("f1", "a.pdf") == "a.pdf"
    assert namer.allocate("f1", "ignored.pdf") == "a.pdf"  # same id
    assert namer.allocate("f2", "a.pdf") == "a_2.pdf"
    assert namer.allocate("f3", "a.pdf") == "a_3.pdf"
    assert namer.allocate("f4", "b.png") == "b.png"


def test_namer_sanitizes_semicolon_in_filename():
    namer = UniqueAttachmentNamer()
    assert namer.allocate("f1", "a;b.pdf") == "a_b.pdf"
    assert namer.allocate("f2", "x；y.png") == "x_y.png"


def test_namer_adds_bin_extension_when_missing():
    namer = UniqueAttachmentNamer()
    assert namer.allocate("f1", "README") == "README.bin"
    assert namer.allocate("f2", "合同") == "合同.bin"


def test_format_attachment_cell():
    assert format_attachment_cell(["a.pdf", "b.png"]) == "a.pdf;b.png"
    assert format_attachment_cell([]) == ""


def test_build_export_zip_structure_compatible_with_import():
    # 最小 xlsx 结构
    xlsx_buf = io.BytesIO()
    with zipfile.ZipFile(xlsx_buf, "w") as zf:
        zf.writestr("[Content_Types].xml", "<Types/>")
        zf.writestr("xl/workbook.xml", "<workbook/>")
    excel_bytes = xlsx_buf.getvalue()
    assert is_xlsx_bytes(excel_bytes)

    zip_buf = build_export_zip(
        excel_bytes,
        {"contract.pdf": b"%PDF", "photo.png": b"PNG"},
    )
    payload = zip_buf.getvalue()

    with unpack_import_zip(payload) as pkg:
        assert pkg.excel_path.name == "data.xlsx"
        assert pkg.resolve("contract.pdf") is not None
        assert pkg.resolve("photo.png") is not None
        assert pkg.resolve("contract.pdf").read_bytes() == b"%PDF"
