#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""ZIP 附件导入：解压与附件解析单测"""
from __future__ import annotations

import io
import zipfile

import pytest

from online_dev.form_data_manager.attachment_import import (
    collect_attachment_fields,
    flatten_list_columns,
    looks_like_filename,
    validate_attachment_names,
)
from online_dev.form_data_manager.zip_import import (
    ZipImportError,
    is_template_hint_cell,
    is_xlsx_bytes,
    is_zip_bytes,
    split_attachment_names,
    unpack_import_zip,
)


def _make_zip(files: dict[str, bytes]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for name, content in files.items():
            zf.writestr(name, content)
    return buf.getvalue()


def test_unpack_unique_xlsx_and_attachments():
    payload = _make_zip(
        {
            "data.xlsx": b"fake-xlsx",
            "attachments/a.pdf": b"%PDF-1.4",
            "attachments/b.png": b"PNG",
        }
    )
    with unpack_import_zip(payload) as pkg:
        assert pkg.excel_path.name == "data.xlsx"
        assert pkg.resolve("a.pdf") is not None
        assert pkg.resolve("B.PNG") is not None  # case-insensitive
        assert pkg.resolve("missing.doc") is None


def test_unpack_prefers_root_xlsx_when_multiple():
    payload = _make_zip(
        {
            "main.xlsx": b"root",
            "nested/other.xlsx": b"nested",
            "attachments/f.txt": b"x",
        }
    )
    with unpack_import_zip(payload) as pkg:
        assert pkg.excel_path.name == "main.xlsx"


def test_unpack_rejects_multiple_root_xlsx():
    payload = _make_zip(
        {
            "a.xlsx": b"1",
            "b.xlsx": b"2",
        }
    )
    with pytest.raises(ZipImportError, match="多个"):
        unpack_import_zip(payload)


def test_unpack_rejects_path_traversal():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("data.xlsx", b"x")
        # zipfile 允许写入带 .. 的名字
        info = zipfile.ZipInfo("../evil.txt")
        zf.writestr(info, b"evil")
    # 危险路径应被跳过，不导致崩溃；xlsx 仍可用
    with unpack_import_zip(buf.getvalue()) as pkg:
        assert pkg.excel_path.name == "data.xlsx"
        assert pkg.resolve("evil.txt") is None


def test_unpack_rejects_duplicate_basename():
    payload = _make_zip(
        {
            "data.xlsx": b"x",
            "attachments/dup.pdf": b"1",
            "other/dup.pdf": b"2",
        }
    )
    with pytest.raises(ZipImportError, match="同名附件"):
        unpack_import_zip(payload)


def test_split_attachment_names():
    assert split_attachment_names("a.pdf;b.png") == ["a.pdf", "b.png"]
    assert split_attachment_names("a.pdf；b.png") == ["a.pdf", "b.png"]
    assert split_attachment_names(" folder/a.pdf ") == ["a.pdf"]
    assert split_attachment_names("") == []
    assert split_attachment_names("填写 ZIP 内附件文件名，多个用分号分隔") == []


def test_is_template_hint_cell():
    assert is_template_hint_cell("示例数据，请删除此行后填写实际数据")
    assert is_template_hint_cell("填写 ZIP 内附件文件名，多个用分号分隔")
    assert not is_template_hint_cell("contract.pdf")


def test_looks_like_filename():
    assert looks_like_filename("a.pdf")
    assert looks_like_filename("a.png;b.docx")
    assert not looks_like_filename("01HXABCDEF1234567890ABCD")
    assert not looks_like_filename("")


def test_collect_attachment_fields():
    form_config = {
        "items": [
            {
                "type": "grid",
                "columns": [
                    {
                        "children": [
                            {
                                "type": "file-selector",
                                "field": "files",
                                "props": {
                                    "multiple": True,
                                    "limit": 3,
                                    "accept": [".pdf", "png"],
                                    "maxSize": 20,
                                },
                            },
                            {
                                "type": "image-selector",
                                "field": "cover",
                                "props": {"multiple": False},
                            },
                            {
                                "type": "input",
                                "field": "title",
                                "props": {},
                            },
                        ]
                    }
                ],
            },
            {
                "type": "sub-table",
                "field": "items",
                "children": [
                    {
                        "type": "file-selector",
                        "field": "sub_file",
                        "props": {},
                    }
                ],
            },
        ]
    }
    fields = collect_attachment_fields(form_config)
    assert set(fields.keys()) == {"files", "cover"}
    assert fields["files"].multiple is True
    assert fields["files"].limit == 3
    assert ".pdf" in fields["files"].accept
    assert ".png" in fields["files"].accept
    assert fields["cover"].multiple is False
    assert fields["cover"].limit == 1
    # image-selector 默认图片扩展名
    assert ".jpg" in fields["cover"].accept
    assert fields["cover"].max_size_mb == 10.0
    assert fields["files"].max_size_mb == 20.0


def test_collect_attachment_fields_in_tabs_items():
    form_config = {
        "items": [
            {
                "type": "tabs",
                "items": [
                    {
                        "label": "Tab1",
                        "children": [
                            {
                                "type": "file-selector",
                                "field": "tab_file",
                                "props": {"multiple": False},
                            }
                        ],
                    }
                ],
            }
        ]
    }
    fields = collect_attachment_fields(form_config)
    assert "tab_file" in fields
    assert fields["tab_file"].max_size_mb == 100.0


def test_validate_attachment_names_requires_zip_for_filenames():
    from online_dev.form_data_manager.attachment_import import AttachmentFieldMeta

    meta = AttachmentFieldMeta(field="files", component_type="file-selector", multiple=True)
    err = validate_attachment_names(["a.pdf"], meta, package=None)
    assert err is not None
    assert "ZIP" in err


def test_validate_attachment_names_with_package():
    from online_dev.form_data_manager.attachment_import import AttachmentFieldMeta

    payload = _make_zip(
        {
            "data.xlsx": b"x",
            "attachments/ok.pdf": b"pdf",
        }
    )
    meta = AttachmentFieldMeta(
        field="files",
        component_type="file-selector",
        multiple=True,
        limit=2,
        accept=[".pdf"],
        max_size_mb=1,
    )
    with unpack_import_zip(payload) as pkg:
        assert validate_attachment_names(["ok.pdf"], meta, pkg) is None
        assert validate_attachment_names(["missing.pdf"], meta, pkg) is not None
        assert validate_attachment_names(["ok.pdf", "ok.pdf", "ok.pdf"], meta, pkg) is not None


def test_blocked_extension():
    from online_dev.form_data_manager.attachment_import import AttachmentFieldMeta

    payload = _make_zip({"data.xlsx": b"x", "attachments/a.exe": b"MZ"})
    meta = AttachmentFieldMeta(
        field="files",
        component_type="file-selector",
        multiple=True,
        accept=[],
    )
    with unpack_import_zip(payload) as pkg:
        err = validate_attachment_names(["a.exe"], meta, pkg)
        assert err is not None
        assert "不允许" in err


def test_jpeg_accept_alias():
    from online_dev.form_data_manager.attachment_import import (
        AttachmentFieldMeta,
        _normalize_accept_list,
    )

    accept = _normalize_accept_list([".jpg"], "file-selector")
    assert ".jpg" in accept and ".jpeg" in accept
    payload = _make_zip({"data.xlsx": b"x", "attachments/a.jpeg": b"img"})
    meta = AttachmentFieldMeta(
        field="img",
        component_type="image-selector",
        multiple=False,
        accept=accept,
    )
    with unpack_import_zip(payload) as pkg:
        assert validate_attachment_names(["a.jpeg"], meta, pkg) is None


def test_flatten_list_columns():
    columns = [
        {
            "type": "group",
            "label": "G",
            "children": [
                {"field": "title", "label": "标题"},
                {"field": "files", "label": "附件"},
            ],
        },
        {"field": "status", "label": "状态"},
    ]
    flat = flatten_list_columns(columns)
    assert [c["field"] for c in flat] == ["title", "files", "status"]


def test_is_xlsx_bytes_vs_import_zip():
    # 最小合法 xlsx 结构（含 Content_Types）
    xlsx_buf = io.BytesIO()
    with zipfile.ZipFile(xlsx_buf, "w") as zf:
        zf.writestr("[Content_Types].xml", "<Types/>")
        zf.writestr("xl/workbook.xml", "<workbook/>")
    xlsx_bytes = xlsx_buf.getvalue()
    assert is_zip_bytes(xlsx_bytes)
    assert is_xlsx_bytes(xlsx_bytes)

    import_zip = _make_zip({"data.xlsx": b"x", "attachments/a.pdf": b"p"})
    assert is_zip_bytes(import_zip)
    assert not is_xlsx_bytes(import_zip)


def test_skip_office_lock_xlsx():
    payload = _make_zip(
        {
            "data.xlsx": b"real",
            "~$data.xlsx": b"lock",
            "attachments/a.pdf": b"p",
        }
    )
    with unpack_import_zip(payload) as pkg:
        assert pkg.excel_path.name == "data.xlsx"


def test_skip_ds_store_from_attachment_index():
    payload = _make_zip(
        {
            "data.xlsx": b"x",
            "attachments/a.pdf": b"p",
            ".DS_Store": b"mac",
            "attachments/.DS_Store": b"mac2",
        }
    )
    with unpack_import_zip(payload) as pkg:
        assert pkg.resolve("a.pdf") is not None
        assert pkg.resolve(".DS_Store") is None


def test_backslash_zip_member_resolves():
    """Windows 风格反斜杠路径应能按 basename 解析。"""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr(zipfile.ZipInfo("attachments\\a.pdf"), b"pdf")
        zf.writestr("data.xlsx", b"x")
    with unpack_import_zip(buf.getvalue()) as pkg:
        assert pkg.resolve("a.pdf") is not None
        assert pkg.resolve("A.PDF") is not None


def test_split_dedupes_case_insensitive():
    assert split_attachment_names("a.pdf;A.PDF;b.png") == ["a.pdf", "b.png"]


def test_english_template_hint():
    assert is_template_hint_cell(
        "Enter ZIP attachment filenames, separated by semicolon"
    )
    assert not is_template_hint_cell("contract.pdf")


def test_looks_like_filename_generic_extension():
    assert looks_like_filename("drawing.dwg")
    assert looks_like_filename("app.apk")
    assert not looks_like_filename("01HXABCDEF1234567890ABCD")


def test_should_resolve_attachment_from_zip_no_extension():
    """无扩展名但 ZIP 内能命中时，仍应按文件名解析。"""
    from online_dev.form_data_manager.attachment_import import (
        should_resolve_attachment_from_zip,
    )

    assert not looks_like_filename("README")
    assert not should_resolve_attachment_from_zip("README", None)

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("attachments/README", b"hello")
        zf.writestr("data.xlsx", b"x")
    with unpack_import_zip(buf.getvalue()) as pkg:
        assert should_resolve_attachment_from_zip("README", pkg)
        # 包内不存在的 fileId 不强制解析
        assert not should_resolve_attachment_from_zip(
            "01HXABCDEF1234567890ABCD", pkg
        )


def test_nfc_filename_resolve():
    """Excel 侧 NFC 与 ZIP 内 NFD 文件名应能匹配。"""
    # NFD: cafe + combining acute；NFC: cafés composed é
    nfd_name = "cafe\u0301.pdf"
    nfc_name = "caf\u00e9.pdf"
    assert nfd_name != nfc_name

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr(f"attachments/{nfd_name}", b"%PDF")
        zf.writestr("data.xlsx", b"x")
    with unpack_import_zip(buf.getvalue()) as pkg:
        assert pkg.resolve(nfc_name) is not None
        assert pkg.resolve(nfd_name) is not None


def test_misnamed_xlsx_as_zip_is_workbook():
    """扩展名为 .zip 但内容是 xlsx 时，应按工作簿识别，而非附件包。"""
    xlsx_buf = io.BytesIO()
    with zipfile.ZipFile(xlsx_buf, "w") as zf:
        zf.writestr("[Content_Types].xml", "<Types/>")
        zf.writestr("xl/workbook.xml", "<workbook/>")
    data = xlsx_buf.getvalue()
    assert is_xlsx_bytes(data)
    # import_from_upload 优先 is_xlsx_bytes，不应走 unpack
    with pytest.raises(ZipImportError):
        # 若误走 unpack：根目录无独立 .xlsx 成员会失败——此处仅证明内容是工作簿
        unpack_import_zip(data)
