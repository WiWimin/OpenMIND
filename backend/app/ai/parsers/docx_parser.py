from __future__ import annotations

from io import BytesIO

from docx import Document
from docx.oxml.ns import qn
from docx.table import Table, _Cell
from docx.text.paragraph import Paragraph

from app.ai.parsers.base import BaseParser, ParsedDocument, ParseError

# 表格转 Markdown：单元格内的竖线要转义，否则会破坏列结构
_PIPE_ESCAPE = "\\|"


def _cell_text(cell: _Cell) -> str:
    """单元格文本压成一行，避免换行把 Markdown 表格行拆断。"""
    return " ".join(cell.text.split()).replace("|", _PIPE_ESCAPE)


def _row_cells(row) -> list[str]:
    """按行取单元格；横向合并的单元格在 python-docx 里会重复出现同一个 <w:tc>，
    用元素同一性把重复项降级为空格子，避免同一内容被重复算成多列。"""
    cells: list[str] = []
    seen: list[object] = []
    for cell in row.cells:
        tc = getattr(cell, "_tc", None)
        if tc is not None and any(tc is previous for previous in seen):
            cells.append("")
            continue
        if tc is not None:
            seen.append(tc)
        cells.append(_cell_text(cell))
    return cells


def _render_table(table: Table, parts: list[str], depth: int = 0) -> None:
    """把表格渲染成 Markdown 表格追加到 `parts`；嵌套表格排在父表之后并缩进标记层级。"""
    rows = [_row_cells(row) for row in table.rows]
    rows = [row for row in rows if any(cell for cell in row)]
    if not rows:
        return

    width = max(len(row) for row in rows)
    normalized = [row + [""] * (width - len(row)) for row in rows]
    header, *body = normalized

    lines = [
        "| " + " | ".join(header) + " |",
        "| " + " | ".join("---" for _ in range(width)) + " |",
    ]
    lines.extend("| " + " | ".join(row) + " |" for row in body)
    if depth:
        lines = [f"{'  ' * depth}> {line}" for line in lines]
    parts.extend(lines)

    nested: list[Table] = []
    for row in table.rows:
        for cell in row.cells:
            nested.extend(cell.tables)
    for child in nested:
        _render_table(child, parts, depth=depth + 1)


def _iter_blocks(document):  # type: ignore[no-untyped-def]
    """按文档顺序产出段落与表格，避免表格全被堆到文末失去上下文。"""
    for child in document.element.body.iterchildren():
        if child.tag == qn("w:p"):
            yield "paragraph", Paragraph(child, document)
        elif child.tag == qn("w:tbl"):
            yield "table", Table(child, document)


class DocxParser(BaseParser):
    parser_name = "docx"

    def parse(self, data: bytes, file_name: str) -> ParsedDocument:
        try:
            document = Document(BytesIO(data))
        except Exception as exc:
            raise ParseError("invalid_file", f"DOCX 文件无法读取或已损坏：{file_name}") from exc

        parts: list[str] = []
        table_count = 0
        table_row_count = 0
        for kind, block in _iter_blocks(document):
            if kind == "paragraph":
                text = block.text.strip()
                if text:
                    parts.append(text)
                continue
            table_count += 1
            table_row_count += len(block.rows)
            _render_table(block, parts)

        content = "\n".join(parts)
        if not content.strip():
            raise ParseError("empty_content", f"DOCX 文件未包含任何文本：{file_name}")

        return ParsedDocument(
            file_name=file_name,
            content=content,
            parser=self.parser_name,
            metadata={
                "paragraph_count": len(document.paragraphs),
                "table_count": table_count,
                "table_row_count": table_row_count,
                # 表格以 Markdown 保留行列结构，索引侧据此整块不切分
                "table_format": "markdown",
                "char_count": len(content),
            },
        )
