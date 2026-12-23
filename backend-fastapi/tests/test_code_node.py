from ai_platform.code_node_runtime import build_code_node_main_inputs
from ai_platform.nodes.builtin.code_node import CodeNode
from ai_platform.workflow_python_code_validation import (
    is_valid_workflow_python_code,
    validate_workflow_python_code,
)


def test_code_node_helper_functions_share_exec_namespace():
    code = """
def helper():
    return 42

def main(inputs):
    return {"result": helper()}
"""
    result = CodeNode.test_execute({"code": code, "timeout": 5})
    assert result["success"] is True
    assert result["output"] == 42


def test_code_node_upstream_helpers_with_multiple_functions():
    code = """
def safe_upstream(node_id, key, default):
    val = upstream(node_id, key)
    return default if val is None else val

def get_start_data():
    return safe_upstream("start-1", "user_input", "")

def main(inputs):
    return {"result": get_start_data()}
"""
    result = CodeNode.test_execute(
        {"code": code, "timeout": 5},
        {"_node_start-1": {"user_input": "hello"}},
    )
    assert result["success"] is True
    assert result["output"] == "hello"


def test_code_node_supports_typed_exception_handling():
    code = """
def main(inputs):
    try:
        value = int(inputs.get("amount") or "bad")
    except ValueError:
        value = 0
    return {"result": value}
"""
    result = CodeNode.test_execute(
        {"code": code, "timeout": 5},
        {"amount": "bad"},
    )
    assert result["success"] is True
    assert result["output"] == 0


def test_code_node_main_inputs_exclude_runtime_helpers():
    inputs_dict = build_code_node_main_inputs(
        context_variables={"_node_start-1": {"user_input": "hello"}},
        user_input="hello",
        input_variables=[{"variable": "amount", "default_value": "1"}],
        exec_namespace={
            "json": {},
            "print": lambda *args, **kwargs: None,
            "upstream": lambda *args, **kwargs: None,
            "main": lambda inputs: None,
            "helper": lambda: None,
            "amount": 1,
        },
    )
    assert "json" not in inputs_dict
    assert "print" not in inputs_dict
    assert "upstream" not in inputs_dict
    assert "main" not in inputs_dict
    assert "helper" not in inputs_dict
    assert inputs_dict["amount"] == 1
    assert inputs_dict["user_input"] == "hello"


def test_code_node_rejects_dunder_attribute_access():
    code = "def main(inputs):\n    return {'result': (1).__class__}"
    assert is_valid_workflow_python_code(code) is False
    assert validate_workflow_python_code(code)


def test_code_node_rejects_forbidden_import_before_exec():
    code = "import os\n\ndef main(inputs):\n    return {'result': 1}"
    result = CodeNode.test_execute({"code": code, "timeout": 5})
    assert result["success"] is False
    assert "import os" in (result.get("error") or "")


def test_code_node_resolves_template_default_with_mock_node_bucket():
    code = """
def main(inputs):
    return {"result": inputs.get("payload")}
"""
    result = CodeNode.test_execute(
        {
            "code": code,
            "timeout": 5,
            "inputs": [
                {
                    "variable": "payload",
                    "default_value": "{{start-1.user_input}}",
                }
            ],
        },
        {"_node_start-1": {"user_input": "resolved"}},
    )
    assert result["success"] is True
    assert result["output"] == "resolved"
