"""表单脚本 AI 意图识别与输出格式单元测试"""
from ai_platform.nodes.builtin.text_to_form_script_node import (
    detect_form_script_user_intent,
    extract_script_code_from_text,
    is_valid_js_script_code,
    resolve_form_script_response_intent,
)


def _always_valid(_code: str) -> bool:
    return True


def _never_valid(_code: str) -> bool:
    return False


def test_detect_chat_questions():
    assert detect_form_script_user_intent('你能干什么？') == 'chat'
    assert detect_form_script_user_intent('如何使用字段脚本') == 'chat'
    assert detect_form_script_user_intent('what can you do') == 'chat'


def test_detect_code_requests():
    assert detect_form_script_user_intent('生成字段联动脚本') == 'code'
    assert detect_form_script_user_intent('帮我写一个按钮点击脚本') == 'code'
    assert detect_form_script_user_intent('根据 amount 计算合计') == 'code'
    assert detect_form_script_user_intent('generate button script') == 'code'


def test_resolve_intent_prefers_chat_rules():
    intent = resolve_form_script_response_intent(
        '你能干什么？',
        {
            'intent': 'code',
            'thought': '演示',
            'script_code': "$setValue('x', 1);",
        },
        script_scenario='button_action',
        is_valid_script=_always_valid,
    )
    assert intent == 'chat'


def test_resolve_intent_uses_llm_code_when_unknown():
    intent = resolve_form_script_response_intent(
        '做一个简单的校验',
        {
            'intent': 'code',
            'thought': '生成校验',
            'script_code': "if (!model.name) return false;",
        },
        script_scenario='form_lifecycle',
        is_valid_script=_always_valid,
    )
    assert intent == 'code'


def test_extract_script_code_from_fence():
    raw = '```javascript\n$setValue("status", "ok");\n```'
    assert extract_script_code_from_text(raw) == '$setValue("status", "ok");'


def test_is_valid_js_rejects_html_document():
    assert is_valid_js_script_code("$setValue('x', 1);") is True
    assert is_valid_js_script_code('<template><div/></template>') is False
    assert is_valid_js_script_code('<script mounted>') is False


def test_resolve_intent_falls_back_to_chat_without_script():
    intent = resolve_form_script_response_intent(
        '随便聊聊',
        {'intent': 'code', 'thought': '好的', 'script_code': ''},
        script_scenario='field_custom',
        is_valid_script=_never_valid,
    )
    assert intent == 'chat'
