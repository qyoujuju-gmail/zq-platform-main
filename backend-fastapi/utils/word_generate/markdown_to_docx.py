"""
轻量 Markdown → docx 转换（不依赖 pandoc）
"""
from __future__ import annotations

import io
import re
from typing import List, Optional, Sequence, Tuple

from docx import Document
from docx.enum.text import WD_PARAGRAPH_ALIGNMENT
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor

INLINE_PATTERN = re.compile(
    r"(\*\*\*[^*]+\*\*\*|\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`)"
)
ORDERED_LIST_RE = re.compile(r"^(\d+)\.\s+(.*)$")
UNORDERED_LIST_RE = re.compile(r"^[-*]\s+(.*)$")
HEADING_RE = re.compile(r"^(#{1,3})\s+(.*)$")
HR_RE = re.compile(r"^(-{3,}|\*{3,}|_{3,})$")
# GFM 表格分隔行：| --- | :---: | ---: |
TABLE_SEP_RE = re.compile(
    r"^\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)+\|?\s*$"
)
BR_RE = re.compile(r"<br\s*/?>", re.IGNORECASE)


def _set_run_font(run, font_name: str, font_size: int, bold: bool = False, italic: bool = False):
    run.bold = bold
    run.italic = italic
    run.font.size = Pt(font_size)
    run.font.name = font_name
    # python-docx 在仅设置 size 时 rFonts 可能为 None，需显式创建
    r_pr = run._element.get_or_add_rPr()
    r_fonts = r_pr.get_or_add_rFonts()
    r_fonts.set(qn("w:eastAsia"), font_name)


def _add_inline_runs(paragraph, text: str, font_name: str, font_size: int):
    if not text:
        return
    pos = 0
    for match in INLINE_PATTERN.finditer(text):
        if match.start() > pos:
            run = paragraph.add_run(text[pos : match.start()])
            _set_run_font(run, font_name, font_size)
        token = match.group(1)
        if token.startswith("***") and token.endswith("***"):
            run = paragraph.add_run(token[3:-3])
            _set_run_font(run, font_name, font_size, bold=True, italic=True)
        elif token.startswith("**") and token.endswith("**"):
            run = paragraph.add_run(token[2:-2])
            _set_run_font(run, font_name, font_size, bold=True)
        elif token.startswith("*") and token.endswith("*"):
            run = paragraph.add_run(token[1:-1])
            _set_run_font(run, font_name, font_size, italic=True)
        elif token.startswith("`") and token.endswith("`"):
            run = paragraph.add_run(token[1:-1])
            _set_run_font(run, "Consolas", max(font_size - 1, 9))
            run.font.color.rgb = RGBColor(0x33, 0x33, 0x33)
        pos = match.end()
    if pos < len(text):
        run = paragraph.add_run(text[pos:])
        _set_run_font(run, font_name, font_size)


def _add_heading(doc: Document, level: int, text: str, font_name: str):
    style_name = f"Heading {level}"
    para = doc.add_paragraph(style=style_name)
    sizes = {1: 18, 2: 14, 3: 12}
    _add_inline_runs(para, text.strip(), font_name, sizes.get(level, 12))
    for run in para.runs:
        run.bold = True


def _add_code_block(doc: Document, lines: List[str], font_name: str, font_size: int):
    para = doc.add_paragraph()
    para.paragraph_format.space_before = Pt(6)
    para.paragraph_format.space_after = Pt(6)
    run = para.add_run("\n".join(lines))
    _set_run_font(run, "Consolas", max(font_size - 1, 9))
    run.font.color.rgb = RGBColor(0x33, 0x33, 0x33)


def _add_hr(doc: Document):
    para = doc.add_paragraph("─" * 30)
    para.alignment = WD_PARAGRAPH_ALIGNMENT.CENTER
    for run in para.runs:
        run.font.color.rgb = RGBColor(0x99, 0x99, 0x99)
        run.font.size = Pt(8)


def _looks_like_table_row(line: str) -> bool:
    stripped = (line or "").strip()
    if not stripped or stripped.startswith("```"):
        return False
    # 至少两列：含一个分隔符 |
    if stripped.count("|") < 1:
        return False
    # 纯分隔行不算数据行，但属于表格结构
    if TABLE_SEP_RE.match(stripped):
        return True
    # 避免把普通句子里的单个 | 误判为表格（要求首尾像表格或至少两个 |）
    if stripped.startswith("|") or stripped.endswith("|"):
        return True
    return stripped.count("|") >= 2


def _split_table_row(line: str) -> List[str]:
    stripped = (line or "").strip()
    if stripped.startswith("|"):
        stripped = stripped[1:]
    if stripped.endswith("|"):
        stripped = stripped[:-1]
    return [cell.strip() for cell in stripped.split("|")]


def _parse_alignments(sep_line: str, col_count: int) -> List[Optional[str]]:
    cells = _split_table_row(sep_line)
    aligns: List[Optional[str]] = []
    for cell in cells:
        token = cell.replace(" ", "")
        if token.startswith(":") and token.endswith(":"):
            aligns.append("center")
        elif token.endswith(":"):
            aligns.append("right")
        elif token.startswith(":"):
            aligns.append("left")
        else:
            aligns.append("left")
    while len(aligns) < col_count:
        aligns.append("left")
    return aligns[:col_count]


def _set_cell_content(
    cell,
    text: str,
    font_name: str,
    font_size: int,
    *,
    bold: bool = False,
    alignment: Optional[str] = None,
):
    # 清空默认段落
    cell.text = ""
    parts = BR_RE.split(text or "")
    align_map = {
        "left": WD_PARAGRAPH_ALIGNMENT.LEFT,
        "center": WD_PARAGRAPH_ALIGNMENT.CENTER,
        "right": WD_PARAGRAPH_ALIGNMENT.RIGHT,
    }
    para_align = align_map.get(alignment or "left", WD_PARAGRAPH_ALIGNMENT.LEFT)

    for idx, part in enumerate(parts):
        para = cell.paragraphs[0] if idx == 0 else cell.add_paragraph()
        para.alignment = para_align
        cleaned = part.strip()
        if cleaned:
            _add_inline_runs(para, cleaned, font_name, font_size)
            if bold:
                for run in para.runs:
                    run.bold = True
        else:
            run = para.add_run("")
            _set_run_font(run, font_name, font_size, bold=bold)


def _add_table(
    doc: Document,
    header: Sequence[str],
    rows: Sequence[Sequence[str]],
    alignments: Sequence[Optional[str]],
    font_name: str,
    font_size: int,
):
    col_count = max(len(header), max((len(r) for r in rows), default=0), 1)
    table = doc.add_table(rows=1 + len(rows), cols=col_count)
    try:
        table.style = "Table Grid"
    except KeyError:
        # 部分环境无内置样式时忽略
        pass

    header_cells = table.rows[0].cells
    for c in range(col_count):
        value = header[c] if c < len(header) else ""
        align = alignments[c] if c < len(alignments) else "left"
        _set_cell_content(
            header_cells[c],
            value,
            font_name,
            font_size,
            bold=True,
            alignment=align,
        )

    for r_idx, row in enumerate(rows):
        cells = table.rows[r_idx + 1].cells
        for c in range(col_count):
            value = row[c] if c < len(row) else ""
            align = alignments[c] if c < len(alignments) else "left"
            _set_cell_content(
                cells[c],
                value,
                font_name,
                font_size,
                alignment=align,
            )

    # 表格后留一点间距
    doc.add_paragraph("")


def _try_parse_table(
    lines: List[str], start: int
) -> Optional[Tuple[List[str], List[List[str]], List[Optional[str]], int]]:
    """从 start 尝试解析 GFM 表格，成功返回 (header, rows, alignments, next_index)。"""
    if start + 1 >= len(lines):
        return None
    header_line = lines[start].strip()
    sep_line = lines[start + 1].strip()
    if not _looks_like_table_row(header_line):
        return None
    if not TABLE_SEP_RE.match(sep_line):
        return None

    header = _split_table_row(header_line)
    if not header:
        return None
    alignments = _parse_alignments(sep_line, len(header))

    rows: List[List[str]] = []
    i = start + 2
    while i < len(lines):
        raw = lines[i]
        stripped = raw.strip()
        if not stripped:
            break
        if not _looks_like_table_row(stripped) or TABLE_SEP_RE.match(stripped):
            break
        rows.append(_split_table_row(stripped))
        i += 1

    return header, rows, alignments, i


def markdown_to_docx_bytes(
    markdown: str,
    *,
    title: str = "",
    font_name: str = "Microsoft YaHei",
    font_size: int = 11,
) -> bytes:
    doc = Document()
    style = doc.styles["Normal"]
    style.font.name = font_name
    style.font.size = Pt(font_size)
    style._element.rPr.rFonts.set(qn("w:eastAsia"), font_name)

    if title:
        _add_heading(doc, 1, title, font_name)

    lines = (markdown or "").replace("\r\n", "\n").replace("\r", "\n").split("\n")
    i = 0
    in_code = False
    code_lines: List[str] = []

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        if stripped.startswith("```"):
            if in_code:
                _add_code_block(doc, code_lines, font_name, font_size)
                code_lines = []
                in_code = False
            else:
                in_code = True
            i += 1
            continue

        if in_code:
            code_lines.append(line)
            i += 1
            continue

        if not stripped:
            i += 1
            continue

        heading = HEADING_RE.match(stripped)
        if heading:
            level = len(heading.group(1))
            _add_heading(doc, level, heading.group(2), font_name)
            i += 1
            continue

        # GFM 表格：当前行表头 + 下一行分隔符（需在 HR 之前判断）
        table = _try_parse_table(lines, i)
        if table:
            header, rows, alignments, next_i = table
            _add_table(doc, header, rows, alignments, font_name, font_size)
            i = next_i
            continue

        if HR_RE.match(stripped):
            _add_hr(doc)
            i += 1
            continue

        unordered = UNORDERED_LIST_RE.match(stripped)
        if unordered:
            para = doc.add_paragraph(style="List Bullet")
            _add_inline_runs(para, unordered.group(1), font_name, font_size)
            i += 1
            continue

        ordered = ORDERED_LIST_RE.match(stripped)
        if ordered:
            para = doc.add_paragraph(style="List Number")
            _add_inline_runs(para, ordered.group(2), font_name, font_size)
            i += 1
            continue

        para = doc.add_paragraph()
        _add_inline_runs(para, stripped, font_name, font_size)
        i += 1

    if in_code and code_lines:
        _add_code_block(doc, code_lines, font_name, font_size)

    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def extract_text_preview(docx_bytes: bytes, max_chars: int = 500) -> str:
    """从生成的 docx 提取文本预览。"""
    buf = io.BytesIO(docx_bytes)
    doc = Document(buf)
    parts: List[str] = []
    total = 0
    for para in doc.paragraphs:
        text = (para.text or "").strip()
        if not text:
            continue
        parts.append(text)
        total += len(text)
        if total >= max_chars:
            break
    if total < max_chars:
        for table in doc.tables:
            for row in table.rows:
                cells = [
                    (cell.text or "").replace("\n", " ").strip()
                    for cell in row.cells
                ]
                text = " | ".join(c for c in cells if c)
                if not text:
                    continue
                parts.append(text)
                total += len(text)
                if total >= max_chars:
                    break
            if total >= max_chars:
                break
    preview = "\n".join(parts)
    if len(preview) > max_chars:
        return preview[:max_chars] + "…"
    return preview
