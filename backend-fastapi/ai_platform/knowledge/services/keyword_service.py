"""
关键词提取服务（结合术语表 + jieba + TF 统计）
"""
import re
from typing import List, Optional

from ai_platform.knowledge.services.term_tokenizer import match_terms_in_text, tokenize_for_search

def build_keyword_source_text(
    content: Optional[str] = None,
    answer: Optional[str] = None,
) -> str:
    """合并分段内容与答案，作为关键词提取源文本"""
    parts = [str(part).strip() for part in (content, answer) if part and str(part).strip()]
    return ' '.join(parts)


_STOP_WORDS = {
    '的', '了', '在', '是', '我', '有', '和', '就', '不', '人', '都', '一',
    '一个', '上', '也', '很', '到', '说', '要', '去', '你', '会', '着',
    '没有', '看', '好', '自己', '这', '他', '她', '它', '我们', '他们',
    '可以', '这个', '那个', '什么', '如果', '因为', '所以', '但是', '而且',
    'the', 'and', 'for', 'are', 'but', 'not', 'you', 'all', 'can',
    'had', 'her', 'was', 'one', 'our', 'out', 'has', 'have', 'been',
    'this', 'that', 'with', 'from', 'they', 'will', 'would', 'there',
}


def extract_keywords(
    text: str,
    termbase: Optional[List[str]] = None,
    max_keywords: int = 10,
) -> List[str]:
    """从文本提取关键词，术语优先，其余使用 jieba + TF"""
    if not text:
        return []

    active_terms = [term.strip() for term in (termbase or []) if term and term.strip()]
    term_hits = match_terms_in_text(text, active_terms)

    tokenized = tokenize_for_search(text, active_terms)
    tokens = [token for token in tokenized.split() if token.strip() and token not in _STOP_WORDS]

    english_words = [
        word.lower()
        for word in re.findall(r'[a-zA-Z]{3,}', text)
        if word.lower() not in _STOP_WORDS
    ]

    word_freq: dict[str, int] = {}
    for word in tokens + english_words:
        if len(word) < 2:
            continue
        word_freq[word] = word_freq.get(word, 0) + 1

    sorted_words = sorted(word_freq.items(), key=lambda item: item[1], reverse=True)
    tf_keywords = [word for word, _ in sorted_words]

    result: List[str] = []
    seen = set()
    for word in term_hits + tf_keywords:
        if word in seen:
            continue
        seen.add(word)
        result.append(word)
        if len(result) >= max_keywords:
            break
    return result
