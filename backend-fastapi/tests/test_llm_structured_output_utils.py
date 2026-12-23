"""结构化输出与 thinking 模式兼容工具测试"""
from ai_platform.utils.llm_attachment_utils import (
    is_tool_choice_unsupported_error,
    should_use_function_calling,
)


def test_should_use_function_calling_qwen_provider():
    assert should_use_function_calling({
        'supports_function_call': True,
        'provider_type': 'qwen',
        'model_name': 'qwen-plus',
    }) is False


def test_should_use_function_calling_reasoning_model():
    assert should_use_function_calling({
        'supports_function_call': True,
        'provider_type': 'openai',
        'model_name': 'deepseek-reasoner',
    }) is False


def test_is_tool_choice_unsupported_error():
    err = Exception(
        "Error code: 400 - {'error': {'message': "
        "'Thinking mode does not support this tool_choice'}}"
    )
    assert is_tool_choice_unsupported_error(err) is True
