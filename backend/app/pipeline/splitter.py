"""文本分块器 - 固定大小 / 递归字符 / 语义分块"""

import re
from typing import Iterator


def split_by_fixed_size(text: str, chunk_size: int = 500, chunk_overlap: int = 50) -> Iterator[str]:
    """
    固定大小分块（按字符数）
    - chunk_size: 每块最大字符数
    - chunk_overlap: 块间重叠字符数
    """
    if len(text) <= chunk_size:
        yield text
        return

    start = 0
    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end]
        yield chunk
        start = end - chunk_overlap
        if start >= len(text):
            break


def _find_best_break(text: str, target_pos: int, window: int = 100) -> int:
    """在目标位置附近找最佳断点（优先句号、换行）"""
    search_start = max(0, target_pos - window)
    search_end = min(len(text), target_pos + window)
    region = text[search_start:search_end]

    # 优先级：句号 → 问号/感叹号 → 换行 → 逗号 → 空格
    for sep in ['。', '！', '？', '\n\n', '\n', '；', '，', '. ', '! ', '? ']:
        pos = region.rfind(sep)
        if pos != -1:
            return search_start + pos + len(sep)

    return target_pos


def split_by_recursive(text: str, chunk_size: int = 500, chunk_overlap: int = 50) -> Iterator[str]:
    """
    递归分块（在句子边界处断开）
    先按段落分，超长段落再按句子分
    """
    paragraphs = text.split('\n')
    current_chunk = ""

    for para in paragraphs:
        para = para.strip()
        if not para:
            continue

        if len(current_chunk) + len(para) <= chunk_size:
            current_chunk += para + '\n'
        else:
            if current_chunk:
                yield current_chunk.strip()
            # 如果单段超长，按句子切
            if len(para) > chunk_size:
                sentences = re.split(r'(?<=[。！？.!?])\s*', para)
                sub_chunk = ""
                for sentence in sentences:
                    if len(sub_chunk) + len(sentence) <= chunk_size:
                        sub_chunk += sentence
                    else:
                        if sub_chunk:
                            yield sub_chunk.strip()
                        # 如果单句仍超长，暴力切
                        if len(sentence) > chunk_size:
                            yield from split_by_fixed_size(sentence, chunk_size, chunk_overlap)
                            sub_chunk = ""
                        else:
                            sub_chunk = sentence
                current_chunk = sub_chunk + '\n' if sub_chunk else ""
            else:
                current_chunk = para + '\n'

    if current_chunk.strip():
        yield current_chunk.strip()


SPLITTERS = {
    "fixed": split_by_fixed_size,
    "recursive": split_by_recursive,
}


def split_text(text: str, strategy: str = "recursive",
               chunk_size: int = 500, chunk_overlap: int = 50) -> list[str]:
    """
    统一入口：按策略分块
    - strategy: "fixed" | "recursive"
    """
    splitter = SPLITTERS.get(strategy, split_by_recursive)
    chunks = list(splitter(text, chunk_size, chunk_overlap))
    # 过滤空块和过短块（< 20字）
    chunks = [c for c in chunks if len(c) >= 20]
    return chunks
