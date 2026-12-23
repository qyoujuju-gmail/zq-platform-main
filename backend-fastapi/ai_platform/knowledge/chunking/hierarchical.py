"""
双层分块：Paragraph（逻辑段）+ Segment（检索块）

第一层按 paragraph_size 切分为逻辑段，第二层在每个逻辑段内切分为检索块。
"""
import logging
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from .base import ChunkResult
from .text_to_chunk import text_to_chunk

logger = logging.getLogger(__name__)

DEFAULT_PARAGRAPH_SIZE = 4096


@dataclass
class ParagraphResult:
    """逻辑段分块结果"""
    content: str
    position: int = 0
    title: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    segments: List[ChunkResult] = field(default_factory=list)


def should_use_hierarchical(
    strategy: str,
    paragraph_size: int,
    chunk_size: int,
) -> bool:
    """非 Q&A 策略且段落尺寸大于检索块尺寸时启用双层分块"""
    if strategy == 'qa':
        return False
    return (paragraph_size or DEFAULT_PARAGRAPH_SIZE) > (chunk_size or 500)


def hierarchical_chunk(
    text: str,
    strategy: str = 'recursive',
    paragraph_size: int = DEFAULT_PARAGRAPH_SIZE,
    chunk_size: int = 500,
    chunk_overlap: int = 50,
    separator: Optional[str] = None,
    metadata: Optional[Dict[str, Any]] = None,
) -> List[ParagraphResult]:
    """
    双层分块：先切逻辑段，再切检索块。

    Returns:
        逻辑段列表，每个逻辑段包含若干检索块
    """
    if not text or not text.strip():
        return []

    metadata = metadata or {}
    paragraph_size = max(paragraph_size, chunk_size)

    from ai_platform.knowledge.chunking import get_chunker

    paragraph_chunker = get_chunker(
        strategy=strategy,
        chunk_size=paragraph_size,
        chunk_overlap=0,
        separator=separator,
    )
    paragraph_chunks = paragraph_chunker.chunk(text, metadata=metadata)
    if not paragraph_chunks:
        return []

    results: List[ParagraphResult] = []
    for para_idx, para_chunk in enumerate(paragraph_chunks):
        para_metadata = dict(para_chunk.metadata or {})
        title = para_metadata.pop('title', None) or para_metadata.pop('header', None)
        if isinstance(title, str):
            title = title.strip() or None

        segment_texts = text_to_chunk(para_chunk.content, chunk_size=chunk_size)
        if not segment_texts:
            segment_texts = [para_chunk.content.strip()]

        segments: List[ChunkResult] = []
        for seg_idx, segment_text in enumerate(segment_texts):
            if not segment_text.strip():
                continue
            segments.append(ChunkResult(
                content=segment_text.strip(),
                position=seg_idx,
                metadata={
                    **para_metadata,
                    'paragraph_position': para_idx,
                    'segment_position': seg_idx,
                    'paragraph_title': title,
                },
            ))

        if not segments:
            continue

        results.append(ParagraphResult(
            content=para_chunk.content.strip(),
            position=para_idx,
            title=title,
            metadata=para_metadata,
            segments=segments,
        ))

    return results


def flatten_to_segments(paragraphs: List[ParagraphResult]) -> List[ChunkResult]:
    """将双层分块结果扁平化为检索块列表（兼容单层预览）"""
    flat: List[ChunkResult] = []
    position = 0
    for paragraph in paragraphs:
        for segment in paragraph.segments:
            flat.append(ChunkResult(
                content=segment.content,
                position=position,
                metadata={
                    **(segment.metadata or {}),
                    'paragraph_position': paragraph.position,
                    'paragraph_title': paragraph.title,
                    'paragraph_preview': paragraph.content[:200],
                },
            ))
            position += 1
    return flat
