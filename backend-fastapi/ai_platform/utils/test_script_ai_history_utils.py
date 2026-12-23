from ai_platform.utils.script_ai_stream_utils import (
    build_current_file_user_message,
    sanitize_assistant_history_content,
    sanitize_script_ai_conversation_history,
    sanitize_speech_channel,
    strip_markdown_code_fences,
)


def test_strip_markdown_code_fences():
    raw = "```html\n<template><div>x</div></template>\n```"
    assert strip_markdown_code_fences(raw) == "<template><div>x</div></template>"

    opened = "```html\n<template><div>x</div></template>"
    assert strip_markdown_code_fences(opened) == "<template><div>x</div></template>"


def test_sanitize_assistant_history_content():
    display = "说明\n\n```html\n<template></template>\n```\n\n已自动写入编辑器"
    assert sanitize_assistant_history_content(display) == "说明"


def test_sanitize_speech_channel_strips_html_document():
    mixed = "已加主题色\n<template><div class='card'></div></template>"
    assert sanitize_speech_channel(mixed) == "已加主题色"


def test_sanitize_script_ai_conversation_history():
    history = [
        {"role": "user", "content": "生成卡片"},
        {
            "role": "assistant",
            "content": "好的\n\n```html\n<template></template>\n```",
        },
    ]
    sanitized = sanitize_script_ai_conversation_history(history)
    assert sanitized == [
        {"role": "user", "content": "生成卡片"},
        {"role": "assistant", "content": "好的"},
    ]


def test_build_current_file_user_message():
    message = build_current_file_user_message("添加主题色", "<template><div></div></template>")
    assert "【当前文件 current_script】" in message
    assert "<template><div></div></template>" in message
    assert "【用户本轮需求】" in message
    assert "添加主题色" in message

    sql_message = build_current_file_user_message(
        "加 LIMIT 10",
        "SELECT 1",
        file_label='current_sql',
        empty_hint='请 edit_mode=write，从零生成完整 SQL。',
    )
    assert "【当前文件 current_sql】" in sql_message

    empty = build_current_file_user_message(
        "生成查询",
        "",
        file_label='current_sql',
        empty_hint='请 edit_mode=write，从零生成完整 SQL。',
    )
    assert "【当前文件 current_sql 为空】" in empty
    assert "完整 SQL" in empty


def test_resolve_script_edit_document_key_sql():
    from ai_platform.utils.script_patch_utils import resolve_script_edit

    result = resolve_script_edit(
        "SELECT 1",
        {
            "edit_mode": "replace",
            "replacements": [{"old_string": "SELECT 1", "new_string": "SELECT 2"}],
        },
        intent="code",
        document_key="sql",
    )
    assert result.ok is True
    assert result.document == "SELECT 2"

    missing = resolve_script_edit(
        "",
        {"edit_mode": "write"},
        intent="code",
        document_key="sql",
    )
    assert missing.ok is False
    assert "sql" in missing.error
