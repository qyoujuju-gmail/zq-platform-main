"""batch_create 与 split_pattern 测试"""
from ai_platform.knowledge.parsing.split_model import paragraphs_from_split
from ai_platform.knowledge.parsing.split_patterns import (
    list_split_patterns,
    resolve_patterns,
    get_patterns_for_file,
)
from ai_platform.knowledge.schemas.document_schema import BatchCreateDocumentInput
from ai_platform.knowledge.services.indexing_service import IndexingService


def test_split_pattern_list():
    patterns = list_split_patterns()
    assert len(patterns) >= 10
    keys = {p['key'] for p in patterns}
    assert 'h1' in keys
    assert 'blank_line' in keys
    assert all(p['pattern'] for p in patterns)


def test_resolve_patterns_by_key():
    compiled = resolve_patterns(['h1', 'blank_line'])
    assert compiled is not None
    assert len(compiled) == 2


def test_resolve_patterns_empty_returns_none():
    assert resolve_patterns(None) is None
    assert resolve_patterns([]) is None


def test_get_patterns_for_file_md_default():
    patterns = get_patterns_for_file('doc.md')
    assert len(patterns) >= 1


def test_chunk_preview_with_h1_pattern():
    md = '# Title A\n\ncontent a\n\n# Title B\n\ncontent b'
    default_result = paragraphs_from_split(md, 'doc.md', limit=4096)
    h1_result = paragraphs_from_split(md, 'doc.md', limit=4096, patterns=['h1'])
    assert len(h1_result) >= len(default_result)


def test_build_index_items_from_confirmed_segments():
    from ai_platform.knowledge.schemas.document_schema import BatchCreateSegmentInput

    segments = [
        BatchCreateSegmentInput(content='seg1', paragraph_position=0, paragraph_title='T1'),
        BatchCreateSegmentInput(content='seg2', paragraph_position=0, paragraph_title='T1'),
        BatchCreateSegmentInput(content='seg3', paragraph_position=1, paragraph_title='T2'),
    ]
    service = IndexingService.__new__(IndexingService)
    items = service._build_index_items_from_confirmed_segments(
        segments,
        source_type='file',
        doc_metadata={'document_id': 'd1'},
        process_rules=None,
    )
    assert len(items) == 3
    assert items[0]['chunk'].content == 'seg1'
    assert items[1]['chunk'].content == 'seg2'
    assert items[2]['chunk'].content == 'seg3'


def test_build_index_items_from_confirmed_paragraphs():
    from ai_platform.knowledge.schemas.document_schema import BatchCreateParagraphInput

    paragraphs = [
        BatchCreateParagraphInput(title='Chapter', content='A' * 600),
    ]
    service = IndexingService.__new__(IndexingService)
    items = service._build_index_items_from_confirmed_paragraphs(
        paragraphs,
        source_type='file',
        chunk_size=200,
        doc_metadata={'document_id': 'd1'},
        process_rules=None,
    )
    assert len(items) >= 2


def test_build_index_items_from_confirmed_qa_paragraphs():
    from ai_platform.knowledge.schemas.document_schema import BatchCreateParagraphInput

    paragraphs = [
        BatchCreateParagraphInput(
            title='FAQ',
            content='answer text',
            problem_list=['question one', 'question two'],
        ),
    ]
    service = IndexingService.__new__(IndexingService)
    items = service._build_index_items_from_confirmed_paragraphs(
        paragraphs,
        source_type='qa',
        chunk_size=500,
        doc_metadata={'document_id': 'd1'},
        process_rules=None,
    )
    assert len(items) == 2
    assert items[0]['chunk'].content == 'question one'
    assert items[0]['chunk'].metadata.get('answer') == 'answer text'


def test_batch_create_document_input_validation():
    try:
        BatchCreateDocumentInput(name='doc', mode='segments')
        assert False, 'should raise'
    except ValueError:
        pass

    doc = BatchCreateDocumentInput(
        name='doc',
        mode='segments',
        segments=[{'content': 'hello'}],
    )
    assert doc.name == 'doc'


def test_build_index_items_from_confirmed_segments_empty_after_clean():
    from ai_platform.knowledge.schemas.document_schema import BatchCreateSegmentInput

    segments = [
        BatchCreateSegmentInput(content='   ', paragraph_position=0),
    ]
    service = IndexingService.__new__(IndexingService)
    items = service._build_index_items_from_confirmed_segments(
        segments,
        source_type='file',
        doc_metadata={'document_id': 'd1'},
        process_rules=None,
    )
    assert items == []

    meta = {'index_mode': 'confirmed'}
    assert meta.get('index_mode') == 'confirmed'
    updated = dict(meta)
    updated.pop('index_mode', None)
    assert 'index_mode' not in updated

    doc = BatchCreateDocumentInput(
        name='doc',
        mode='segments',
        segments=[{'content': 'hello'}],
        source_file_id='f1',
        index_options={'patterns': ['h2'], 'with_filter': True},
    )
    meta = {
        'index_mode': 'confirmed',
        'index_options': doc.index_options.model_dump() if doc.index_options else None,
        'source_file_id': doc.source_file_id,
    }
    assert meta['index_mode'] == 'confirmed'
    assert meta['index_options']['patterns'] == ['h2']
