"""文档解析器 - PDF / Word / Markdown / TXT → 纯文本"""

import io
from app.utils.exceptions import ValidationError


def parse_pdf(file_bytes: bytes) -> str:
    """解析 PDF，提取文字和页码信息"""
    import fitz  # PyMuPDF

    doc = fitz.open(stream=file_bytes, filetype="pdf")
    texts = []
    for page_num, page in enumerate(doc, start=1):
        text = page.get_text("text")
        if text.strip():
            texts.append(f"[页码 {page_num}]\n{text}")
    doc.close()

    if not texts:
        raise ValidationError("PDF 文件中未提取到文字内容，可能是扫描件图片")
    return "\n\n".join(texts)


def parse_docx(file_bytes: bytes) -> str:
    """解析 Word 文档"""
    from docx import Document

    doc = Document(io.BytesIO(file_bytes))
    texts = []
    for para in doc.paragraphs:
        if para.text.strip():
            texts.append(para.text)

    # 也提取表格中的文字
    for table in doc.tables:
        for row in table.rows:
            row_text = " | ".join(cell.text for cell in row.cells if cell.text.strip())
            if row_text.strip():
                texts.append(row_text)

    if not texts:
        raise ValidationError("Word 文档中未提取到文字内容")
    return "\n\n".join(texts)


def parse_md(file_bytes: bytes) -> str:
    """解析 Markdown"""
    import markdown
    from bs4 import BeautifulSoup

    text = file_bytes.decode("utf-8", errors="replace")
    html = markdown.markdown(text)
    soup = BeautifulSoup(html, "html.parser")
    return soup.get_text("\n", strip=True)


def parse_txt(file_bytes: bytes) -> str:
    """解析纯文本"""
    return file_bytes.decode("utf-8", errors="replace")


PARSERS = {
    "pdf": parse_pdf,
    "docx": parse_docx,
    "md": parse_md,
    "txt": parse_txt,
}


def parse_document(file_bytes: bytes, file_type: str) -> str:
    """统一入口：根据类型选择解析器，返回纯文本"""
    parser = PARSERS.get(file_type.lower())
    if not parser:
        raise ValidationError(f"不支持的文件类型: {file_type}")
    return parser(file_bytes)
