#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""form_file_access 归属提取单元测试"""
from online_dev.form_data_manager.form_file_access import list_record_attachment_ids


def test_list_record_attachment_ids_main_and_sub():
    form_config = {
        "items": [
            {"type": "file-selector", "field": "files", "props": {"multiple": True}},
            {"type": "image-selector", "field": "cover", "props": {}},
            {
                "type": "sub-table",
                "field": "items",
                "children": [
                    {"type": "file-selector", "field": "attach", "props": {"multiple": True}},
                    {"type": "input", "field": "name", "props": {}},
                ],
            },
        ]
    }
    record = {
        "id": "1",
        "files": ["f1", "f2"],
        "cover": "img1",
        "sub_tables": {
            "items": [
                {"attach": ["s1"], "name": "a"},
                {"attach": "s2", "name": "b"},
            ]
        },
    }
    ids = list_record_attachment_ids(form_config, record)
    assert ids == {"f1", "f2", "img1", "s1", "s2"}


def test_list_record_attachment_ids_ignores_unrelated():
    form_config = {
        "items": [
            {"type": "file-selector", "field": "files", "props": {}},
            {"type": "input", "field": "title", "props": {}},
        ]
    }
    record = {
        "files": "only1",
        "title": "not-a-file-id",
        "other": "x",
    }
    ids = list_record_attachment_ids(form_config, record)
    assert ids == {"only1"}


def test_list_record_attachment_ids_signature_and_ocr():
    form_config = {
        "items": [
            {"type": "signature-pad", "field": "sign", "props": {}},
            {"type": "ai-image-ocr", "field": "ocr_img", "props": {}},
            {"type": "input", "field": "title", "props": {}},
        ]
    }
    record = {
        "sign": "sig1",
        "ocr_img": "ocr1",
        "title": "x",
    }
    ids = list_record_attachment_ids(form_config, record)
    assert ids == {"sig1", "ocr1"}


def test_list_record_attachment_ids_custom_block():
    form_config = {
        "items": [
            {
                "type": "custom-block",
                "field": "block1",
                "props": {
                    "templateHtml": (
                        '<fd-field type="file-selector" field="blk_file"></fd-field>'
                        '<fd-field type="signature-pad" field="blk_sign"></fd-field>'
                        '<fd-field type="input" field="blk_name"></fd-field>'
                        '<fd-field type="sub-table" field="lines">'
                        '<fd-field type="image-selector" field="line_img"></fd-field>'
                        '</fd-field>'
                    )
                },
            }
        ]
    }
    record = {
        "blk_file": "f1",
        "blk_sign": "s1",
        "blk_name": "n",
        "sub_tables": {"lines": [{"line_img": "li1"}]},
    }
    ids = list_record_attachment_ids(form_config, record)
    assert ids == {"f1", "s1", "li1"}
