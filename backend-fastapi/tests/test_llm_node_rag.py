"""LLM 节点 RAG 配置生效测试"""
from ai_platform.nodes.base import NodeContext
from ai_platform.nodes.builtin.llm_node import LLMNode


def test_llm_auto_inject_disabled_skips_rag():
    node = LLMNode({
        'auto_inject_rag_instructions': False,
        'rag_context_variable': 'knowledge_context',
    })
    context = NodeContext(variables={'knowledge_context': '[1] KB 内容'})
    prompt = node._apply_rag_system_prompt(context, '你是助手')
    assert prompt == '你是助手'
    assert '# 参考资料' not in prompt


def test_llm_auto_inject_reads_flat_context_variable():
    node = LLMNode({
        'auto_inject_rag_instructions': True,
        'rag_context_variable': 'knowledge_context',
    })
    context = NodeContext(variables={'knowledge_context': '[1] KB 内容'})
    prompt = node._apply_rag_system_prompt(context, '你是助手')
    assert '# 参考资料' in prompt
    assert '[1] KB 内容' in prompt


def test_llm_auto_inject_falls_back_when_rag_variable_empty():
    node = LLMNode({
        'auto_inject_rag_instructions': True,
        'rag_context_variable': '   ',
    })
    context = NodeContext(variables={'knowledge_context': '[1] KB 内容'})
    prompt = node._apply_rag_system_prompt(context, '你是助手')
    assert '[1] KB 内容' in prompt


def test_llm_auto_inject_reads_node_scoped_context_variable():
    node = LLMNode({
        'auto_inject_rag_instructions': True,
        'rag_context_variable': 'kb-1.knowledge_context',
    })
    context = NodeContext(variables={
        '_node_kb-1': {
            'knowledge_context': '[1] 节点作用域内容',
            'knowledge_results': [],
        },
        'knowledge_context': '[1] 节点作用域内容',
    })
    prompt = node._apply_rag_system_prompt(context, '你是助手')
    assert '[1] 节点作用域内容' in prompt


def test_llm_strip_history_citations_when_enabled():
    node = LLMNode({'strip_history_citations': True})
    context = NodeContext(conversation_history=[
        {'role': 'user', 'content': '问题'},
        {'role': 'assistant', 'content': '回答内容[1]。'},
    ])
    cleaned = node._get_conversation_history_messages(context)
    assert cleaned[1]['content'] == '回答内容。'


def test_llm_strip_history_citations_when_disabled():
    node = LLMNode({'strip_history_citations': False})
    context = NodeContext(conversation_history=[
        {'role': 'assistant', 'content': '回答内容[1]。'},
    ])
    cleaned = node._get_conversation_history_messages(context)
    assert cleaned[0]['content'] == '回答内容[1]。'


def test_llm_avoids_duplicate_context_when_template_embedded():
    node = LLMNode({
        'auto_inject_rag_instructions': True,
        'rag_context_variable': 'knowledge_context',
    })
    kb_text = '[1] (来源: doc.pdf, 相似度: 0.90)\n正文'
    context = NodeContext(variables={'knowledge_context': kb_text})
    system_prompt = f'你是助手\n\n{kb_text}'
    prompt = node._apply_rag_system_prompt(context, system_prompt)
    assert prompt.count(kb_text) == 1
    assert '# 参考资料' in prompt
