"""
术语表分词工具（对齐  jieba 用户词典 + cut_all）
"""
import time
from threading import RLock
from typing import Dict, List, Tuple

import jieba

_tokenizer_cache: Dict[Tuple[str, ...], Tuple[float, jieba.Tokenizer]] = {}
_tokenizer_cache_lock = RLock()
_TOKENIZER_CACHE_TTL = 60 * 60


def _build_tokenizer(user_words: List[str]) -> jieba.Tokenizer:
    """创建带用户词典的分词器，相同词表缓存 1 小时"""
    cache_key = tuple(sorted({word.strip() for word in user_words if word and word.strip()}))
    now = time.time()
    with _tokenizer_cache_lock:
        cached = _tokenizer_cache.get(cache_key)
        if cached and now - cached[0] < _TOKENIZER_CACHE_TTL:
            return cached[1]
        expired_keys = [key for key, value in _tokenizer_cache.items() if now - value[0] >= _TOKENIZER_CACHE_TTL]
        for key in expired_keys:
            _tokenizer_cache.pop(key, None)

    tokenizer = jieba.Tokenizer()
    for word in cache_key:
        tokenizer.add_word(word)

    with _tokenizer_cache_lock:
        _tokenizer_cache[cache_key] = (time.time(), tokenizer)
    return tokenizer


def tokenize_for_search(text: str, user_words: List[str] | None = None) -> str:
    """使用 jieba cut_all 分词，空格连接（索引/查询侧一致）"""
    if not text:
        return ""
    words = [word.strip() for word in (user_words or []) if word and word.strip()]
    if words:
        tokens = _build_tokenizer(words).lcut(text, cut_all=True)
    else:
        tokens = jieba.lcut(text, cut_all=True)
    return " ".join(token for token in tokens if token.strip())


def match_terms_in_text(text: str, terms: List[str]) -> List[str]:
    """最长优先匹配文本中出现的术语"""
    if not text or not terms:
        return []

    unique_terms = sorted(
        {term.strip() for term in terms if term and term.strip()},
        key=len,
        reverse=True,
    )
    matched: List[str] = []
    occupied = [False] * len(text)

    for term in unique_terms:
        start = 0
        while True:
            idx = text.find(term, start)
            if idx == -1:
                break
            if not any(occupied[idx:idx + len(term)]):
                matched.append(term)
                for pos in range(idx, idx + len(term)):
                    occupied[pos] = True
            start = idx + 1
    return matched


def prepare_fulltext_query(raw_query: str, terms: List[str]) -> Tuple[str, List[str]]:
    """构建 ES 全文检索查询文本与术语关键词"""
    active_terms = [term.strip() for term in terms if term and term.strip()]
    if not active_terms:
        return raw_query, []
    matched = match_terms_in_text(raw_query, active_terms)
    tokenized = tokenize_for_search(raw_query, active_terms)
    search_text = tokenized or raw_query
    return search_text, matched
