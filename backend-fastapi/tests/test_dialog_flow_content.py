"""Agent dialog_flow 内容提取辅助函数测试"""
from ai_platform.services.agent_service import _update_dialog_flow_content


def test_update_from_assistant_message_primary():
    content = _update_dialog_flow_content('', {
        'type': 'assistant_message',
        'source': 'primary',
        'accumulated_content': 'hello world',
    })
    assert content == 'hello world'


def test_update_from_llm_chunk():
    content = _update_dialog_flow_content('', {
        'type': 'llm_chunk',
        'accumulated_content': 'chunked',
    })
    assert content == 'chunked'


def test_chat_mode_complete_prefers_streamed_content():
    content = _update_dialog_flow_content('existing', {
        'type': 'complete',
        'chat_mode': True,
        'streamed_content': 'from stream',
        'outputs': {'output': 'from end'},
    })
    assert content == 'existing'


def test_chat_mode_complete_uses_streamed_when_empty():
    content = _update_dialog_flow_content('', {
        'type': 'complete',
        'chat_mode': True,
        'streamed_content': 'from stream',
        'outputs': {'output': 'from end'},
    })
    assert content == 'from stream'
