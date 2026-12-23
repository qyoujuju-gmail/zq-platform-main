"""术语表分词与关键词提取单元测试"""
from ai_platform.knowledge.services.keyword_service import (
    build_keyword_source_text,
    extract_keywords,
)
from ai_platform.knowledge.services.term_tokenizer import (
    match_terms_in_text,
    prepare_fulltext_query,
    tokenize_for_search,
)
from ai_platform.knowledge.fulltext_store.query_builder import build_segment_search_query


def test_match_terms_in_text_longest_first():
    text = "我们使用知识库检索引擎做全文检索"
    terms = ["知识库", "知识库检索", "全文检索"]
    matched = match_terms_in_text(text, terms)
    assert "知识库检索" in matched
    assert "全文检索" in matched
    assert "知识库" not in matched


def test_tokenize_for_search_with_custom_terms():
    text = "知识库检索"
    tokenized = tokenize_for_search(text, ["知识库检索"])
    assert "知识库检索" in tokenized.split()


def test_prepare_fulltext_query():
    query, term_keywords = prepare_fulltext_query(
        "请介绍知识库检索",
        ["知识库检索", "Elasticsearch"],
    )
    assert query
    assert "知识库检索" in term_keywords


def test_extract_keywords_prioritizes_terms():
    text = "知识库检索系统支持 Elasticsearch 全文检索"
    keywords = extract_keywords(
        text,
        termbase=["知识库检索", "Elasticsearch"],
        max_keywords=5,
    )
    assert "知识库检索" in keywords
    assert "Elasticsearch" in keywords
    term_index_kb = keywords.index("知识库检索")
    term_index_es = keywords.index("Elasticsearch")
    assert term_index_kb < len(keywords)
    assert term_index_es < len(keywords)


def test_build_keyword_source_text():
    assert build_keyword_source_text('问题', '答案') == '问题 答案'
    assert build_keyword_source_text('问题', None) == '问题'
    assert build_keyword_source_text(None, '答案') == '答案'


def test_extract_keywords_includes_answer_terms():
    text = '问题内容'
    answer = 'Elasticsearch 全文检索说明'
    keywords = extract_keywords(
        build_keyword_source_text(text, answer),
        termbase=['Elasticsearch'],
        max_keywords=5,
    )
    assert 'Elasticsearch' in keywords


def test_build_segment_search_query_with_term_keywords():
    body = build_segment_search_query(
        query="知识库检索",
        knowledge_base_ids=["kb1"],
        top_k=5,
        term_keywords=["知识库检索"],
    )
    bool_query = body["query"]["bool"]
    assert "should" in bool_query
    assert bool_query["minimum_should_match"] == 1
    assert {"terms": {"keywords": ["知识库检索"], "boost": 3.0}} in bool_query["should"]
