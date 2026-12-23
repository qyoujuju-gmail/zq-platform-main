"""Elasticsearch 索引配置单元测试"""
from ai_platform.knowledge.fulltext_store.elasticsearch_store import (
    _build_index_settings,
    _is_ik_missing_error,
    build_annotations_index_mappings,
    build_segments_index_mappings,
)


def test_build_index_settings_with_ik():
    settings = _build_index_settings(True)
    assert "analysis" in settings
    assert settings["analysis"]["analyzer"]["ik_index"]["tokenizer"] == "ik_max_word"


def test_build_index_settings_without_ik():
    assert _build_index_settings(False) == {}


def test_build_segments_mappings_ik_vs_standard():
    ik = build_segments_index_mappings(True)
    std = build_segments_index_mappings(False)
    assert ik["properties"]["content"]["analyzer"] == "ik_index"
    assert "analyzer" not in std["properties"]["content"]


def test_build_annotations_mappings_ik_vs_standard():
    ik = build_annotations_index_mappings(True)
    std = build_annotations_index_mappings(False)
    assert ik["properties"]["question"]["search_analyzer"] == "ik_search"
    assert "analyzer" not in std["properties"]["question"]


def test_is_ik_missing_error():
    assert _is_ik_missing_error(Exception("Custom Analyzer [ik_index] failed to find tokenizer under name [ik_max_word]"))
    assert not _is_ik_missing_error(Exception("other error"))
