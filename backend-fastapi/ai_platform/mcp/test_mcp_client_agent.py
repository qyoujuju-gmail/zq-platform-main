"""MCP Client / Agent 工具单元测试（不依赖真实外部服务）。"""
from __future__ import annotations

import pytest

from ai_platform.mcp.agent_tools import (
    is_remote_tool_name,
    list_platform_specs_for_agent,
    normalize_tool_config,
)
from ai_platform.mcp.audit import summarize_args
from ai_platform.mcp.providers.remote import (
    build_llm_tool_name,
    infer_risk,
    is_remote_llm_tool_name,
    parse_prefixed_name,
    prefix_tool_name,
)
from ai_platform.mcp.protocol import McpToolError


def test_build_llm_tool_name_openai_safe():
    name = build_llm_tool_name("github", "create_issue")
    assert name.startswith("mcp_")
    assert all(c.isalnum() or c == "_" for c in name)
    assert len(name) <= 64
    assert is_remote_llm_tool_name(name)
    assert is_remote_tool_name(name)


def test_build_llm_tool_name_sanitizes_and_unique():
    used = set()
    a = build_llm_tool_name("my-server", "read:file", used)
    b = build_llm_tool_name("my-server", "read:file", used)
    assert a != b
    assert ":" not in a
    assert "-" not in a


def test_prefix_tool_name_compat():
    full = prefix_tool_name("github", "search_repos")
    assert full.startswith("mcp_github_")


def test_parse_prefixed_name_basic():
    code, name = parse_prefixed_name("mcp_github_create_issue")
    assert code == "github"
    assert name == "create_issue"


def test_parse_invalid_tool_name():
    with pytest.raises(McpToolError):
        parse_prefixed_name("zq_list_forms")
    with pytest.raises(McpToolError):
        parse_prefixed_name("mcp_")


def test_infer_risk():
    assert infer_risk("search_repos") == "read"
    assert infer_risk("create_issue") == "write"
    assert infer_risk("delete_file") == "write"
    assert infer_risk("list_tools") == "read"
    assert infer_risk("search_updates") == "read"
    assert infer_risk("get_output") == "read"


def test_normalize_tool_config_defaults():
    cfg = normalize_tool_config(None)
    assert cfg["enable_platform_tools"] is False
    assert cfg["platform_tool_names"] is None
    assert cfg["platform_allow_write"] is False


def test_list_platform_specs_disabled():
    specs = list_platform_specs_for_agent({"enable_platform_tools": False})
    assert specs == []


def test_list_platform_specs_read_only():
    specs = list_platform_specs_for_agent(
        {
            "enable_platform_tools": True,
            "platform_tool_names": None,
            "platform_allow_write": False,
        }
    )
    assert specs
    assert all(s.risk == "read" for s in specs)
    assert any(s.name == "zq_search_knowledge" for s in specs)
    assert not any(s.name == "zq_form_data_create" for s in specs)


def test_list_platform_specs_whitelist():
    specs = list_platform_specs_for_agent(
        {
            "enable_platform_tools": True,
            "platform_tool_names": ["zq_search_knowledge"],
            "platform_allow_write": False,
        }
    )
    assert len(specs) == 1
    assert specs[0].name == "zq_search_knowledge"


def test_summarize_args_generic_keys():
    summary = summarize_args({"foo": "bar", "baz": 1})
    assert "arg_keys" in summary
    assert "foo" in summary["arg_keys"]
