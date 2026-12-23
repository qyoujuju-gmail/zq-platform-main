"""Apply unique string replacements to script documents (Cursor-style patches)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Literal, Optional

from ai_platform.utils.script_ai_stream_utils import strip_markdown_code_fences

EditMode = Literal['replace', 'write']


@dataclass
class ScriptReplacement:
    old_string: str
    new_string: str


@dataclass
class ApplyReplacementsResult:
    ok: bool
    document: str = ''
    error: str = ''
    applied: int = 0


@dataclass
class ResolveScriptEditResult:
    ok: bool
    edit_mode: Optional[EditMode] = None
    document: str = ''
    replacements: List[Dict[str, str]] = field(default_factory=list)
    error: str = ''
    fallback_to_write: bool = False


def normalize_replacements(raw: Any) -> List[ScriptReplacement]:
    if not isinstance(raw, list):
        return []

    result: List[ScriptReplacement] = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        old_string = str(item.get('old_string', '') or '')
        if not old_string:
            continue
        new_string = str(item.get('new_string', '') or '')
        result.append(ScriptReplacement(old_string=old_string, new_string=new_string))
    return result


def normalize_edit_mode(raw: Any) -> Optional[EditMode]:
    value = str(raw or '').strip().lower()
    if value in ('replace', 'write'):
        return value  # type: ignore[return-value]
    return None


def apply_unique_replacements(
    source: str,
    replacements: List[ScriptReplacement],
) -> ApplyReplacementsResult:
    document = source or ''
    if not replacements:
        return ApplyReplacementsResult(ok=False, document=document, error='replacements 为空')

    applied = 0
    for index, replacement in enumerate(replacements, start=1):
        count = document.count(replacement.old_string)
        if count == 0:
            return ApplyReplacementsResult(
                ok=False,
                document=document,
                error=f'第 {index} 处替换未找到匹配文本',
                applied=applied,
            )
        if count > 1:
            return ApplyReplacementsResult(
                ok=False,
                document=document,
                error=f'第 {index} 处替换文本不唯一（匹配 {count} 次）',
                applied=applied,
            )
        document = document.replace(replacement.old_string, replacement.new_string, 1)
        applied += 1

    return ApplyReplacementsResult(ok=True, document=document, applied=applied)


def resolve_script_edit(
    current_script: str,
    llm_result: Dict[str, Any],
    *,
    intent: str,
    document_key: str = 'script_document',
) -> ResolveScriptEditResult:
    """Resolve write/replace edit. ``document_key`` selects the full-text field
    (``script_document`` / ``script_code`` / ``sql`` / ``code``).
    """
    current = (current_script or '').strip()
    fallback_document = strip_markdown_code_fences(
        str(llm_result.get(document_key, '') or '').strip(),
    )
    if not fallback_document and document_key != 'script_document':
        fallback_document = strip_markdown_code_fences(
            str(llm_result.get('script_document', '') or '').strip(),
        )
    replacements = normalize_replacements(llm_result.get('replacements'))
    replacement_payload = [
        {'old_string': item.old_string, 'new_string': item.new_string}
        for item in replacements
    ]
    edit_mode = normalize_edit_mode(llm_result.get('edit_mode'))

    if intent != 'code':
        return ResolveScriptEditResult(ok=True, edit_mode=None, document='')

    if edit_mode == 'replace':
        if not replacements:
            if fallback_document:
                return ResolveScriptEditResult(
                    ok=True,
                    edit_mode='write',
                    document=fallback_document,
                    replacements=[],
                    fallback_to_write=True,
                )
            return ResolveScriptEditResult(
                ok=False,
                edit_mode='replace',
                error='edit_mode=replace 但 replacements 为空',
            )

        if not current:
            if fallback_document:
                return ResolveScriptEditResult(
                    ok=True,
                    edit_mode='write',
                    document=fallback_document,
                    replacements=[],
                    fallback_to_write=True,
                )
            return ResolveScriptEditResult(
                ok=False,
                edit_mode='replace',
                error='当前脚本文档为空，无法应用局部替换，请使用 write 模式',
            )

        patch_result = apply_unique_replacements(current, replacements)
        if patch_result.ok:
            return ResolveScriptEditResult(
                ok=True,
                edit_mode='replace',
                document=patch_result.document,
                replacements=replacement_payload,
            )

        if fallback_document:
            return ResolveScriptEditResult(
                ok=True,
                edit_mode='write',
                document=fallback_document,
                replacements=[],
                fallback_to_write=True,
            )

        return ResolveScriptEditResult(
            ok=False,
            edit_mode='replace',
            error=patch_result.error,
            replacements=replacement_payload,
        )

    if edit_mode == 'write' or not current:
        if fallback_document:
            return ResolveScriptEditResult(
                ok=True,
                edit_mode='write',
                document=fallback_document,
                replacements=[],
            )
        return ResolveScriptEditResult(
            ok=False,
            edit_mode='write',
            error=f'未提供完整 {document_key}',
        )

    # Legacy / unspecified edit_mode: prefer full document, else try replace on current
    if fallback_document:
        return ResolveScriptEditResult(
            ok=True,
            edit_mode='write',
            document=fallback_document,
            replacements=[],
        )

    if replacements and current:
        patch_result = apply_unique_replacements(current, replacements)
        if patch_result.ok:
            return ResolveScriptEditResult(
                ok=True,
                edit_mode='replace',
                document=patch_result.document,
                replacements=replacement_payload,
            )
        return ResolveScriptEditResult(
            ok=False,
            edit_mode='replace',
            error=patch_result.error,
            replacements=replacement_payload,
        )

    return ResolveScriptEditResult(
        ok=False,
        edit_mode=edit_mode,
        error=(
            f'未能解析有效的脚本修改（需要 edit_mode=write 的 {document_key} '
            '或 edit_mode=replace 的 replacements）'
        ),
    )
