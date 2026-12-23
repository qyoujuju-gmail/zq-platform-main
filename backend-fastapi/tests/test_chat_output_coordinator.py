"""ChatOutputCoordinator 单元测试"""
from ai_platform.services.chat_output_coordinator import (
    ChatOutputCoordinator,
    get_llm_stream_to_chat,
    is_chat_trigger,
    parse_template_vars,
    template_references_variable,
)


def _rag_graph():
    nodes = [
        {'id': 'start-1', 'type': 'start', 'data': {}},
        {
            'id': 'llm-1',
            'type': 'llm',
            'data': {
                'use_streaming': True,
                'stream_to_chat': True,
                'output_variable': 'llm_response',
            },
        },
        {
            'id': 'end-1',
            'type': 'end',
            'data': {
                'output': '{{llm-1.llm_response}}',
                'chat_output_mode': 'auto',
            },
        },
    ]
    edges = [
        {'source': 'start-1', 'target': 'llm-1'},
        {'source': 'llm-1', 'target': 'end-1'},
    ]
    return nodes, edges


def test_is_chat_trigger():
    assert is_chat_trigger('agent') is True
    assert is_chat_trigger('api') is False


def test_parse_template_vars():
    assert parse_template_vars('{{ llm_response }}') == ['llm_response']
    assert parse_template_vars('{{llm-1.llm_response}}') == ['llm-1.llm_response']


def test_template_references_variable():
    assert template_references_variable('{{llm-1.llm_response}}', 'llm-1', 'llm_response')
    assert not template_references_variable('{{other}}', 'llm-1', 'llm_response')


def test_get_llm_stream_to_chat_fallback():
    assert get_llm_stream_to_chat({'use_streaming': True}) is True
    assert get_llm_stream_to_chat({'stream_to_chat': False, 'use_streaming': True}) is False


def test_mode_a_llm_streams_end_result_only():
    nodes, edges = _rag_graph()
    coord = ChatOutputCoordinator('agent', nodes, edges)
    assert coord.should_emit_llm_chunk_to_chat('llm-1', nodes[1]['data'])
    assert not coord.should_emit_end_answer('end-1', nodes[2]['data'], 'hello')


def test_mode_b_end_emits_llm_silent():
    nodes, edges = _rag_graph()
    nodes[1]['data']['stream_to_chat'] = False
    nodes[1]['data']['use_streaming'] = False
    coord = ChatOutputCoordinator('agent', nodes, edges)
    assert not coord.should_emit_llm_chunk_to_chat('llm-1', nodes[1]['data'])
    assert coord.should_emit_end_answer('end-1', nodes[2]['data'], 'hello')


def test_end_result_only_mode():
    nodes, edges = _rag_graph()
    nodes[2]['data']['chat_output_mode'] = 'result_only'
    coord = ChatOutputCoordinator('agent', nodes, edges)
    assert coord.should_emit_llm_chunk_to_chat('llm-1', nodes[1]['data'])
    assert not coord.should_emit_end_answer('end-1', nodes[2]['data'], 'hello')


def test_complete_event_chat_mode_strips_display():
    nodes, edges = _rag_graph()
    coord = ChatOutputCoordinator('agent', nodes, edges)
    coord.record_llm_chunk('llm-1', 'streamed answer')
    payload = coord.build_complete_event(
        run_id='run-1',
        status='completed',
        run_outputs={'output': 'streamed answer'},
        elapsed_time=100,
        total_tokens=10,
    )
    assert payload['chat_mode'] is True
    assert payload['display_output'] is None
    assert payload['streamed_content'] == 'streamed answer'
    assert payload['outputs']['output'] == 'streamed answer'


def test_complete_event_chat_mode_fallback_output():
    nodes, edges = _rag_graph()
    coord = ChatOutputCoordinator('agent', nodes, edges)
    payload = coord.build_complete_event(
        run_id='run-1',
        status='completed',
        run_outputs={'output': 'saved at end'},
        elapsed_time=50,
        total_tokens=5,
    )
    assert payload['streamed_content'] == 'saved at end'


def test_api_mode_end_display_output():
    nodes, edges = _rag_graph()
    coord = ChatOutputCoordinator('api', nodes, edges)
    payload = coord.build_complete_event(
        run_id='run-1',
        status='completed',
        run_outputs={'output': 'api result'},
        elapsed_time=50,
        total_tokens=5,
    )
    assert payload['chat_mode'] is False
    assert payload['display_output'] == 'api result'


def test_intermediate_message_always_emits():
    nodes, edges = _rag_graph()
    coord = ChatOutputCoordinator('agent', nodes, edges)
    emit, is_intermediate = coord.should_emit_message_answer(
        {'message_role': 'intermediate'},
        '正在检索…',
    )
    assert emit is True
    assert is_intermediate is True


def test_wrap_llm_chunk_includes_assistant_message():
    nodes, edges = _rag_graph()
    coord = ChatOutputCoordinator('agent', nodes, edges)
    events = coord.wrap_llm_chunk('llm-1', nodes[1]['data'], 'Hi', 'Hi')
    types = [e['type'] for e in events]
    assert 'llm_chunk' in types
    assert 'assistant_message' in types


def test_wrap_answer_chat_mode_only_assistant_message():
    nodes, edges = _rag_graph()
    coord = ChatOutputCoordinator('agent', nodes, edges)
    events = coord.wrap_answer('end-1', 'end', 'hello')
    assert len(events) == 1
    assert events[0]['type'] == 'assistant_message'


def test_wrap_answer_api_mode_keeps_answer():
    nodes, edges = _rag_graph()
    coord = ChatOutputCoordinator('api', nodes, edges)
    events = coord.wrap_answer('end-1', 'end', 'hello')
    assert len(events) == 1
    assert events[0]['type'] == 'answer'


def test_intermediate_message_does_not_set_primary_source():
    nodes, edges = _rag_graph()
    coord = ChatOutputCoordinator('agent', nodes, edges)
    coord.record_llm_chunk('llm-1', 'main answer')
    events = coord.wrap_message_event(
        'msg-1',
        {'message_role': 'intermediate'},
        '正在检索…',
    )
    assert len(events) == 1
    assert events[0]['source'] == 'intermediate'
    assert coord.session.primary_source == 'llm:llm-1'


def test_primary_channel_follows_graph_order():
    """多个 LLM 时，应选取能到达 End 的主路径 LLM，而非任意顺序"""
    nodes = [
        {'id': 'start-1', 'type': 'start', 'data': {}},
        {
            'id': 'llm-draft',
            'type': 'llm',
            'data': {'stream_to_chat': True, 'output_variable': 'draft'},
        },
        {
            'id': 'llm-final',
            'type': 'llm',
            'data': {'stream_to_chat': True, 'output_variable': 'final'},
        },
        {
            'id': 'end-1',
            'type': 'end',
            'data': {
                'output': '{{llm-final.final}}',
                'chat_output_mode': 'auto',
            },
        },
    ]
    edges = [
        {'source': 'start-1', 'target': 'llm-draft'},
        {'source': 'llm-draft', 'target': 'llm-final'},
        {'source': 'llm-final', 'target': 'end-1'},
    ]
    coord = ChatOutputCoordinator('agent', nodes, edges)
    assert coord.should_emit_llm_chunk_to_chat('llm-final', nodes[2]['data'])
    assert not coord.should_emit_llm_chunk_to_chat('llm-draft', nodes[1]['data'])


def test_detect_conflicts():
    nodes, edges = _rag_graph()
    nodes[2]['data']['chat_output_mode'] = 'emit'
    coord = ChatOutputCoordinator('agent', nodes, edges)
    warnings = coord.detect_conflicts()
    assert len(warnings) >= 1
