"""
检索块切分工具

参考  text_to_chunk：在逻辑段（Paragraph）内按标点优先切分为更小的检索块（Segment）。
"""
import re
from typing import List


def text_to_chunk(text: str, chunk_size: int = 256) -> List[str]:
    """
    将段落文本切分为检索块列表。

    优先在句号、问号、感叹号、分号、换行等标点处切分，
    超长片段再硬切到 chunk_size。
    """
    if not text or not text.strip():
        return []

    chunk_size = max(chunk_size, 50)
    split_pattern = rf'.{{1,{chunk_size}}}[。.\！!；;?\n]'
    max_pattern = rf'.{{1,{chunk_size}}}'

    result: List[str] = []
    for chunk in [text]:
        matched = re.findall(split_pattern, chunk, flags=re.DOTALL)
        for piece in matched:
            stripped = piece.strip()
            if stripped:
                result.append(stripped)

        remainder_parts = re.split(split_pattern, chunk, flags=re.DOTALL)
        for part in remainder_parts:
            if not part:
                continue
            stripped = part.strip()
            if not stripped:
                continue
            if len(stripped) < chunk_size:
                result.append(stripped)
            else:
                for hard_piece in re.findall(max_pattern, stripped, flags=re.DOTALL):
                    hard_stripped = hard_piece.strip()
                    if hard_stripped:
                        result.append(hard_stripped)

    return result or [text.strip()]
