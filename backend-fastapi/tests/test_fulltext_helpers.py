"""全文检索辅助函数单元测试"""
from ai_platform.knowledge.services.document_service import normalize_search_keyword


def test_normalize_search_keyword():
    assert normalize_search_keyword(None) is None
    assert normalize_search_keyword("") is None
    assert normalize_search_keyword("   ") is None
    assert normalize_search_keyword("  hello  ") == "hello"
