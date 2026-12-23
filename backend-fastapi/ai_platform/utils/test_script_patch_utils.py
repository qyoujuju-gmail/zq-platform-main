from ai_platform.utils.script_patch_utils import (
    apply_unique_replacements,
    normalize_replacements,
    resolve_script_edit,
    ScriptReplacement,
)


def test_apply_unique_replacements_success():
    source = '.card { background: #fff; color: #333; }'
    result = apply_unique_replacements(
        source,
        [ScriptReplacement('background: #fff;', 'background: linear-gradient(90deg, red, blue);')],
    )
    assert result.ok is True
    assert 'linear-gradient' in result.document
    assert result.applied == 1


def test_apply_unique_replacements_not_found():
    result = apply_unique_replacements(
        '.card { background: #fff; }',
        [ScriptReplacement('.missing {}', '.new {}')],
    )
    assert result.ok is False
    assert '未找到' in result.error


def test_apply_unique_replacements_not_unique():
    source = 'color: red;\ncolor: red;'
    result = apply_unique_replacements(
        source,
        [ScriptReplacement('color: red;', 'color: blue;')],
    )
    assert result.ok is False
    assert '不唯一' in result.error


def test_apply_unique_replacements_sequential():
    source = 'aaa bbb ccc'
    result = apply_unique_replacements(
        source,
        [
            ScriptReplacement('aaa', 'AAA'),
            ScriptReplacement('bbb', 'BBB'),
        ],
    )
    assert result.ok is True
    assert result.document == 'AAA BBB ccc'


def test_resolve_script_edit_replace_success():
    current = '<template><div class="card">x</div></template>'
    result = resolve_script_edit(
        current,
        {
            'edit_mode': 'replace',
            'replacements': [
                {
                    'old_string': '<div class="card">x</div>',
                    'new_string': '<div class="card theme">x</div>',
                }
            ],
        },
        intent='code',
    )
    assert result.ok is True
    assert result.edit_mode == 'replace'
    assert 'theme' in result.document


def test_resolve_script_edit_replace_fallback_to_write():
    current = '<template><div>x</div></template>'
    fallback = '<template><div>full rewrite</div></template>'
    result = resolve_script_edit(
        current,
        {
            'edit_mode': 'replace',
            'replacements': [{'old_string': 'missing', 'new_string': 'new'}],
            'script_document': fallback,
        },
        intent='code',
    )
    assert result.ok is True
    assert result.edit_mode == 'write'
    assert result.document == fallback
    assert result.fallback_to_write is True
    assert result.replacements == []


def test_resolve_script_edit_write_empty_current():
    doc = '<template><div>new</div></template>'
    result = resolve_script_edit(
        '',
        {'edit_mode': 'write', 'script_document': doc},
        intent='code',
    )
    assert result.ok is True
    assert result.edit_mode == 'write'
    assert result.document == doc


def test_resolve_script_edit_replace_empty_replacements_errors():
    result = resolve_script_edit(
        'const a = 1;',
        {'edit_mode': 'replace'},
        intent='code',
        document_key='script_code',
    )
    assert result.ok is False
    assert 'replacements 为空' in result.error


def test_resolve_script_edit_replace_empty_with_fallback_write():
    result = resolve_script_edit(
        'const a = 1;',
        {'edit_mode': 'replace', 'script_code': 'const a = 2;'},
        intent='code',
        document_key='script_code',
    )
    assert result.ok is True
    assert result.edit_mode == 'write'
    assert result.fallback_to_write is True
    assert result.document == 'const a = 2;'


def test_resolve_script_edit_chat():
    result = resolve_script_edit(
        'anything',
        {'edit_mode': 'replace', 'replacements': [{'old_string': 'a', 'new_string': 'b'}]},
        intent='chat',
    )
    assert result.ok is True
    assert result.document == ''
