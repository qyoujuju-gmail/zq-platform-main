"""自定义区块脚本 AI 意图识别单元测试"""
from ai_platform.nodes.builtin.text_to_custom_block_script_node import (
    TextToCustomBlockScriptNode,
    detect_custom_block_user_intent,
    resolve_custom_block_response_intent,
)


def _always_valid(_doc: str) -> bool:
    return True


def _never_valid(_doc: str) -> bool:
    return False


def test_detect_chat_questions():
    assert detect_custom_block_user_intent('你能干什么？') == 'chat'
    assert detect_custom_block_user_intent('你是谁') == 'chat'
    assert detect_custom_block_user_intent('如何使用在线脚本') == 'chat'
    assert detect_custom_block_user_intent('明暗主题怎么用') == 'chat'
    assert detect_custom_block_user_intent('如何适配暗色模式') == 'chat'
    assert detect_custom_block_user_intent('$setFieldProp 怎么用') == 'chat'
    assert detect_custom_block_user_intent('如何动态必填') == 'chat'
    assert detect_custom_block_user_intent('渐变色怎么做') == 'chat'
    assert detect_custom_block_user_intent('what can you do') == 'chat'


def test_detect_code_requests():
    assert detect_custom_block_user_intent('生成订单汇总区块') == 'code'
    assert detect_custom_block_user_intent('帮我写一个审核按钮') == 'code'
    assert detect_custom_block_user_intent('根据 amount 计算合计') == 'code'
    assert detect_custom_block_user_intent('generate summary block') == 'code'
    assert detect_custom_block_user_intent('每行显示3个组件') == 'code'


def test_resolve_intent_prefers_chat_rules_over_llm_code():
    intent = resolve_custom_block_response_intent(
        '你能干什么？',
        {
            'intent': 'code',
            'thought': '演示能力',
            'script_document': '<template><div/></template>',
        },
        is_valid_script_document=_always_valid,
    )
    assert intent == 'chat'


def test_resolve_intent_uses_llm_code_when_rules_unknown():
    intent = resolve_custom_block_response_intent(
        '做一个简单的展示',
        {
            'intent': 'code',
            'thought': '生成展示模板',
            'script_document': '<template><div/></template>',
        },
        is_valid_script_document=_always_valid,
    )
    assert intent == 'code'


def test_resolve_intent_falls_back_to_chat_without_script():
    intent = resolve_custom_block_response_intent(
        '随便聊聊',
        {'intent': 'code', 'thought': '好的', 'script_document': ''},
        is_valid_script_document=_never_valid,
    )
    assert intent == 'chat'


def test_valid_script_document_requires_non_empty_template():
    node = TextToCustomBlockScriptNode({})
    assert node._is_valid_script_document('<template><div/></template>') is True
    assert node._is_valid_script_document('<script mounted>init()</script>') is False
    assert (
        node._is_valid_script_document(
            '<template></template><script mounted>init()</script>'
        )
        is False
    )
