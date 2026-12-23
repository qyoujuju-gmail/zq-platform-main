"""文档解析测试"""
import asyncio

from ai_platform.knowledge.parsing.base import get_title_row_index_dict
from ai_platform.knowledge.parsing.buffer import make_get_buffer
from ai_platform.knowledge.parsing.handlers.document.csv import CsvHandler
from ai_platform.knowledge.parsing.handlers.document.text import TextHandler
from ai_platform.knowledge.parsing.handlers.qa.csv import CsvQaHandler
from ai_platform.knowledge.parsing.handlers.table.csv import CsvTableHandler
from ai_platform.knowledge.parsing.split_model import paragraphs_from_split, smart_split_paragraph
from ai_platform.knowledge.parsing.types import ParseFile


def test_smart_split_paragraph():
    text = '第一句。第二句。' + 'x' * 300
    parts = smart_split_paragraph(text, 100)
    assert len(parts) >= 2


def test_split_model_md():
    md = '# Title\n\nparagraph content\n\n## Sub\n\nmore'
    result = paragraphs_from_split(md, 'doc.md', limit=4096)
    assert len(result) >= 1
    assert any('content' in p for p in result)


def test_qa_title_row_mapping():
    mapping = get_title_row_index_dict(['分段标题', '分段内容', '问题'])
    assert mapping['title'] == 0
    assert mapping['content'] == 1
    assert mapping['problem_list'] == 2


def test_csv_handler():
    async def run():
        content = b'name,value\nfoo,bar\nbaz,qux\n'
        f = ParseFile(name='t.csv', buffer=content, file_ext='.csv')
        handler = CsvHandler()
        docs = await handler.handle(f, make_get_buffer(content), limit=4096, with_filter=False)
        assert docs[0].paragraphs
        assert '|' in docs[0].paragraphs[0].content

    asyncio.run(run())


def test_text_handler_md():
    async def run():
        content = '# Hello\n\nworld'.encode('utf-8')
        f = ParseFile(name='t.md', buffer=content, file_ext='.md')
        handler = TextHandler()
        docs = await handler.handle(f, make_get_buffer(content), limit=4096, with_filter=False)
        assert docs[0].paragraphs

    asyncio.run(run())


def test_qa_csv_handler():
    async def run():
        content = 'title,content,problem\nT1,C1,P1\n'.encode('utf-8')
        f = ParseFile(name='qa.csv', buffer=content, file_ext='.csv')
        handler = CsvQaHandler()
        docs = await handler.handle(f, make_get_buffer(content))
        assert docs[0].paragraphs[0].content == 'C1'
        assert docs[0].paragraphs[0].problem_list

    asyncio.run(run())


def test_split_model_title_not_in_body():
    """标题与正文格式不一致时不应崩溃"""
    md = 'Intro paragraph without heading.\n\n# Real Title\n\nBody text here.'
    result = paragraphs_from_split(md, 'doc.md', limit=4096)
    assert isinstance(result, list)


def test_match_file_ext_by_file_ext_field():
    from ai_platform.knowledge.parsing.base import match_file_ext
    from ai_platform.knowledge.parsing.types import ParseFile

    f = ParseFile(name='upload', buffer=b'%PDF', file_ext='.pdf')
    assert match_file_ext(f, '.pdf')


def test_parse_result_is_empty_qa_whitespace_problems():
    from ai_platform.knowledge.parsing.types import ParseResult, ParsedDocument, ParagraphDraft

    result = ParseResult(documents=[
        ParsedDocument(name='qa', paragraphs=[
            ParagraphDraft(content='', problem_list=['', '  ']),
        ]),
    ])
    assert result.is_empty is True

    result2 = ParseResult(documents=[
        ParsedDocument(name='qa', paragraphs=[
            ParagraphDraft(content='answer', problem_list=['Q1']),
        ]),
    ])
    assert result2.is_empty is False


def test_table_csv_handler():
    async def run():
        content = 'k1,k2\nv1,v2\n'.encode('utf-8')
        f = ParseFile(name='t.csv', buffer=content, file_ext='.csv')
        handler = CsvTableHandler()
        docs = await handler.handle(f, make_get_buffer(content))
        assert 'k1:' in docs[0].paragraphs[0].content

    asyncio.run(run())
