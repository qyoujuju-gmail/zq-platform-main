"""fd-field AI 组件参考加载器测试"""
import json
from pathlib import Path

from ai_platform.fd_field_component_guide_loader import (
    get_fd_field_component_guide_text,
    load_fd_field_component_guide,
)


def test_fd_field_component_guide_json_exists():
    data_path = (
        Path(__file__).resolve().parents[1]
        / 'data'
        / 'fd_field_component_guide.json'
    )
    assert data_path.is_file(), 'run pnpm generate:fd-field-ai-guide first'


def test_fd_field_component_guide_has_all_types():
    data = load_fd_field_component_guide()
    assert data.get('typesCount') == 52
    supported = data.get('supportedTypes') or []
    assert 'input' in supported
    assert 'sub-table' in supported
    assert 'zq-tabs' in supported
    assert 'zq-mark' in supported


def test_fd_field_component_guide_text_contains_props():
    text = get_fd_field_component_guide_text()
    assert 'type="input"' in text
    assert '"clearable"' in text
    assert 'props 默认值' in text
