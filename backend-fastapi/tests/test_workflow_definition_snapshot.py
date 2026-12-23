"""工作流运行定义快照辅助函数测试"""
from types import SimpleNamespace

from ai_platform.services.workflow_service import _definition_from_run


def test_definition_from_run_prefers_snapshot():
    run = SimpleNamespace(
        definition_snapshot={
            'nodes': [{'id': 'llm-1', 'type': 'llm'}],
            'edges': [],
        },
        use_draft=False,
    )
    workflow = SimpleNamespace(
        definition={'nodes': [{'id': 'draft-llm', 'type': 'llm'}], 'edges': []},
        published_definition={'nodes': [{'id': 'pub-llm', 'type': 'llm'}], 'edges': []},
    )
    definition = _definition_from_run(run, workflow)
    assert definition['nodes'][0]['id'] == 'llm-1'


def test_definition_from_run_falls_back_to_published():
    run = SimpleNamespace(definition_snapshot={}, use_draft=False)
    workflow = SimpleNamespace(
        definition={'nodes': [{'id': 'draft-llm', 'type': 'llm'}], 'edges': []},
        published_definition={'nodes': [{'id': 'pub-llm', 'type': 'llm'}], 'edges': []},
    )
    definition = _definition_from_run(run, workflow)
    assert definition['nodes'][0]['id'] == 'pub-llm'
