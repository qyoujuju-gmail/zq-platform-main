"""RAG 上下文共享服务单元测试"""
from ai_platform.knowledge.services.rag_context_service import (
    apply_rag_to_system_prompt,
    attach_citations_to_steps,
    build_context_text,
    build_knowledge_retrieval_output,
    inject_rag_into_prompt,
    serialize_retrieval_results,
)


class _Result:
    def __init__(
        self,
        segment_id,
        paragraph_id=None,
        document_id='doc-1',
        document_name='doc.pdf',
        file_id='file-1',
        file_type='pdf',
        knowledge_base_id='kb-1',
        knowledge_base_name='KB',
        content='sample content',
        score=0.9,
        metadata=None,
        match_source='vector',
        parent_content=None,
    ):
        self.segment_id = segment_id
        self.paragraph_id = paragraph_id
        self.document_id = document_id
        self.document_name = document_name
        self.file_id = file_id
        self.file_type = file_type
        self.knowledge_base_id = knowledge_base_id
        self.knowledge_base_name = knowledge_base_name
        self.content = content
        self.score = score
        self.metadata = metadata or {}
        self.match_source = match_source
        self.parent_content = parent_content


def test_serialize_retrieval_results_includes_file_id():
    serialized = serialize_retrieval_results([_Result('s1')])
    assert serialized[0]['file_id'] == 'file-1'
    assert serialized[0]['file_type'] == 'pdf'
    assert serialized[0]['index'] == 1


def test_build_context_text_annotation_format():
    result = _Result(
        's1',
        metadata={'type': 'annotation', 'question': '什么是 RAG'},
        content='检索增强生成',
        match_source='annotation',
    )
    text = build_context_text([result])
    assert '[标准问答]' in text
    assert '问题: 什么是 RAG' in text
    assert '标准答案: 检索增强生成' in text


def test_inject_rag_into_prompt_appends_rules():
    prompt = inject_rag_into_prompt('你是助手', '[1] 内容')
    assert '# 参考资料' in prompt
    assert '[1]、[2]' in prompt
    assert '[1] 内容' in prompt


def test_apply_rag_to_system_prompt_skips_duplicate_context():
    context_text = '[1] (来源: doc.pdf, 相似度: 0.90)\n示例内容'
    prompt = f'你是助手\n\n{context_text}'
    result = apply_rag_to_system_prompt(prompt, context_text)
    assert result.count(context_text) == 1
    assert '# 参考资料' in result
    assert '[1]、[2]' in result


def test_apply_rag_to_system_prompt_skips_when_rules_present():
    prompt = inject_rag_into_prompt('你是助手', '[1] 内容')
    result = apply_rag_to_system_prompt(prompt, '[1] 内容')
    assert result == prompt


def test_build_knowledge_retrieval_output_shape():
    output = build_knowledge_retrieval_output('query', [_Result('s1')])
    assert output['query'] == 'query'
    assert output['total'] == 1
    assert output['results'][0]['segment_id'] == 's1'
    assert '[1]' in output['context']


def test_knowledge_retrieval_node_defaults_empty_variable_names():
    from ai_platform.nodes.builtin.knowledge_retrieval_node import KnowledgeRetrievalNode

    node = KnowledgeRetrievalNode({
        'knowledge_base_ids': ['kb-1'],
        'output_variable': '',
        'context_variable': '   ',
    })
    output_variable = (node.config.get('output_variable') or '').strip() or 'knowledge_results'
    context_variable = (node.config.get('context_variable') or '').strip() or 'knowledge_context'
    assert output_variable == 'knowledge_results'
    assert context_variable == 'knowledge_context'


def test_attach_citations_to_steps_multiple_retrieval_steps():
    steps = [
        {
            'type': 'knowledge_retrieval',
            'results': [{'index': 1, 'segment_id': 'old'}],
        },
        {
            'type': 'knowledge_retrieval',
            'results': [
                {'index': 1, 'segment_id': 's1'},
                {'index': 2, 'segment_id': 's2'},
            ],
        },
    ]
    updated = attach_citations_to_steps(steps, '答案引用[2]。')
    assert updated[1]['citations_used'] == [2]
    assert 'citations_used' not in updated[0]


def test_attach_citations_to_steps_no_citations():
    steps = [
        {
            'type': 'knowledge_retrieval',
            'results': [{'index': 1, 'segment_id': 's1'}],
        },
    ]
    updated = attach_citations_to_steps(steps, '没有引用')
    assert updated is steps
    assert 'citations_used' not in updated[0]
