"""文本清洗器 - 去噪声、规范化"""

import re


def clean_text(text: str) -> str:
    """清洗文本：去多余空白、乱码、空行等"""
    # 去掉控制字符（保留常见空白）
    text = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]', '', text)

    # 统一换行
    text = text.replace('\r\n', '\n').replace('\r', '\n')

    # 多个空行合并为一个
    text = re.sub(r'\n{3,}', '\n\n', text)

    # 每行去首尾空白
    lines = [line.strip() for line in text.split('\n')]
    text = '\n'.join(lines)

    # 去掉连续的空行（只保留一个）
    text = re.sub(r'\n\s*\n', '\n\n', text)

    # 去除超长空白序列
    text = re.sub(r' {3,}', '  ', text)

    return text.strip()
