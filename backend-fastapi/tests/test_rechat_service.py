"""Re-chat 去重服务单元测试"""
from ai_platform.knowledge.services.rechat_service import (
    build_reasoning_steps_from_workflow_logs,
    build_retrieval_reasoning_step,
    extract_citation_indices,
    extract_ids_from_reasoning_steps,
    filter_retrieval_results,
    normalize_query_text,
    strip_citation_markers_from_content,
)


class _Result:
    def __init__(
        self,
        segment_id,
        paragraph_id=None,
        document_id='doc-1',
        document_name='doc.pdf',
        knowledge_base_id='kb-1',
        knowledge_base_name='KB',
        content='sample content for preview',
        score=0.9,
        match_source='vector',
    ):
        self.segment_id = segment_id
        self.paragraph_id = paragraph_id
        self.document_id = document_id
        self.document_name = document_name
        self.knowledge_base_id = knowledge_base_id
        self.knowledge_base_name = knowledge_base_name
        self.content = content
        self.score = score
        self.match_source = match_source


def test_normalize_query_text():
    assert normalize_query_text('  hello  ') == 'hello'
    assert normalize_query_text('') == ''


def test_normalize_workflow_user_input():
    from ai_platform.knowledge.services.rechat_service import normalize_workflow_user_input

    assert normalize_workflow_user_input('  问题  ') == '问题'
    assert normalize_workflow_user_input('问题\n[附件: a.pdf]\n内容') == '问题'
    assert normalize_workflow_user_input('问题\n[图片 OCR 识别结果: a.png]\n文字') == '问题'


def test_extract_ids_from_reasoning_steps():
    steps = [{
        'type': 'knowledge_retrieval',
        'query': '什么是 RAG',
        'results': [
            {'segment_id': 's1', 'paragraph_id': 'p1'},
            {'segment_id': 's2', 'paragraph_id': 'p1'},
        ],
    }]
    segment_ids, paragraph_ids = extract_ids_from_reasoning_steps(steps)
    assert sorted(segment_ids) == ['s1', 's2']
    assert paragraph_ids == ['p1']


def test_filter_retrieval_results():
    results = [
        _Result('s1', 'p1'),
        _Result('s2', 'p2'),
        _Result('s3', None),
    ]
    filtered = filter_retrieval_results(
        results,
        exclude_segment_ids=['s1'],
        exclude_paragraph_ids=['p2'],
    )
    assert [item.segment_id for item in filtered] == ['s3']


def test_build_retrieval_reasoning_step():
    step = build_retrieval_reasoning_step('query', [_Result('s1', 'p1')])
    assert step['type'] == 'knowledge_retrieval'
    assert step['query'] == 'query'
    assert step['content'] == '检索到 1 条相关结果'
    assert step['results'][0]['segment_id'] == 's1'
    assert step['results'][0]['paragraph_id'] == 'p1'
    assert step['results'][0]['index'] == 1
    assert step['results'][0]['knowledge_base_id'] == 'kb-1'
    assert step['results'][0]['content_preview']


def test_extract_citation_indices():
    assert extract_citation_indices('答案来自资料[1]和[2]。', 3) == [1, 2]
    assert extract_citation_indices('兼容格式(参考[1])', 2) == [1]
    assert extract_citation_indices('无效引用[9]', 2) == []
    assert extract_citation_indices('链接[1](https://example.com)不应命中', 2) == []


def test_strip_citation_markers_from_content():
    assert (
        strip_citation_markers_from_content('吲达帕胺用于治疗高血压[1]。')
        == '吲达帕胺用于治疗高血压。'
    )
    assert (
        strip_citation_markers_from_content('兼容格式(参考[1])和[2]')
        == '兼容格式和'
    )
    assert strip_citation_markers_from_content('链接[1](https://example.com)') == '链接[1](https://example.com)'


def test_build_reasoning_steps_from_workflow_logs():
    logs = [{
        'node_type': 'knowledge_retrieval',
        'output': {
            'query': '什么是 RAG',
            'results': [
                {'segment_id': 's1', 'paragraph_id': 'p1'},
            ],
        },
    }]
    steps = build_reasoning_steps_from_workflow_logs(logs)
    assert len(steps) == 1
    assert steps[0]['results'][0]['segment_id'] == 's1'


def test_build_reasoning_steps_preserves_content_preview():
    logs = [{
        'node_type': 'knowledge_retrieval',
        'output': {
            'query': '感冒怎么办',
            'results': [
                {
                    'index': 1,
                    'segment_id': 's1',
                    'document_name': '感康.md',
                    'content_preview': '感冒时可使用感康等药物缓解症状。',
                    'score': 0.75,
                },
            ],
        },
    }]
    steps = build_reasoning_steps_from_workflow_logs(logs)
    assert steps[0]['results'][0]['content_preview'] == '感冒时可使用感康等药物缓解症状。'


def test_extract_ids_from_multiple_reasoning_steps():
    steps = [
        {
            'type': 'knowledge_retrieval',
            'query': 'q1',
            'results': [{'segment_id': 's1', 'paragraph_id': 'p1'}],
        },
        {
            'type': 'knowledge_retrieval',
            'query': 'q1',
            'results': [{'segment_id': 's2', 'paragraph_id': 'p2'}],
        },
    ]
    segment_ids, paragraph_ids = extract_ids_from_reasoning_steps(steps)
    assert sorted(segment_ids) == ['s1', 's2']
    assert sorted(paragraph_ids) == ['p1', 'p2']


def test_build_reasoning_steps_from_workflow_logs_with_node_meta():
    logs = [{
        'node_type': 'knowledge_retrieval',
        'node_id': 'kb-1',
        'node_label': '知识库检索',
        'output': {
            'query': '什么是 RAG',
            'results': [
                {
                    'index': 1,
                    'segment_id': 's1',
                    'file_id': 'file-1',
                    'document_name': 'doc.pdf',
                },
            ],
        },
    }]
    steps = build_reasoning_steps_from_workflow_logs(logs)
    assert steps[0]['node_id'] == 'kb-1'
    assert steps[0]['results'][0]['file_id'] == 'file-1'


def test_trim_history_for_rechat():
    from ai_platform.knowledge.services.rechat_service import trim_history_for_rechat

    history = [
        {'role': 'user', 'content': '问题1'},
        {'role': 'assistant', 'content': '回答1'},
        {'role': 'user', 'content': '问题2'},
        {'role': 'assistant', 'content': '回答2'},
    ]
    trimmed = trim_history_for_rechat(history, '问题1', '问题1-新')
    assert trimmed == [
        {'role': 'user', 'content': '问题1-新'},
    ]

    trimmed_second = trim_history_for_rechat(history, '问题2', '问题2-新')
    assert trimmed_second == [
        {'role': 'user', 'content': '问题1'},
        {'role': 'assistant', 'content': '回答1'},
        {'role': 'user', 'content': '问题2-新'},
    ]
