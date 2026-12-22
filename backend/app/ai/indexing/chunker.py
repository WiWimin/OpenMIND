from __future__ import annotations

import re
from dataclasses import dataclass

_SENTENCE_BOUNDARY = re.compile(r"(?<=[。！？!?])\s*|\n+")
# Markdown 表格的分隔行，例如 `| --- | :---: |`
_TABLE_SEPARATOR = re.compile(r"^\|(?:\s*:?-{3,}:?\s*\|)+\s*$")

CHUNK_SIZE = 800
CHUNK_OVERLAP = 120


@dataclass(frozen=True)
class _Unit:
    text: str
    # 表格块整块作为切分单元，避免表头与数据行被拆到不同分块
    is_table: bool = False


def split_text(
    text: str, *, chunk_size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP
) -> list[str]:
    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("overlap 必须满足 0 <= overlap < chunk_size")
    normalized = text.replace("\r\n", "\n").replace("\r", "\n").strip()
    if not normalized:
        return []
    if len(normalized) <= chunk_size:
        return [normalized]

    chunks: list[str] = []
    current = ""
    for unit in _units(normalized, chunk_size):
        if not current:
            current = unit.text
            continue
        if len(current) + len(unit.text) + 1 <= chunk_size:
            current = f"{current}\n{unit.text}"
        else:
            chunks.append(current)
            # 表格块不接上一块的尾部重叠，保证表头和数据从同一行开始
            tail = current[-overlap:] if overlap and not unit.is_table else ""
            current = f"{tail}{unit.text}" if tail else unit.text
    if current:
        chunks.append(current)
    return chunks


def _units(text: str, chunk_size: int) -> list[_Unit]:
    """把正文拆成切分单元：普通文本按句子边界切，表格按整块（超大表按行+重复表头）。"""
    units: list[_Unit] = []
    buffer: list[str] = []

    def flush_text() -> None:
        if not buffer:
            return
        block = "\n".join(buffer)
        buffer.clear()
        units.extend(_Unit(piece) for piece in _segment(block, chunk_size))

    lines = text.split("\n")
    index = 0
    while index < len(lines):
        if not _is_table_line(lines[index]):
            buffer.append(lines[index])
            index += 1
            continue
        flush_text()
        table_lines: list[str] = []
        while index < len(lines) and _is_table_line(lines[index]):
            table_lines.append(lines[index].strip())
            index += 1
        units.extend(_table_units(table_lines, chunk_size))
    flush_text()
    return [unit for unit in units if unit.text.strip()]


def _is_table_line(line: str) -> bool:
    stripped = line.strip()
    return len(stripped) > 1 and stripped.startswith("|") and stripped.endswith("|")


def _table_units(lines: list[str], chunk_size: int) -> list[_Unit]:
    block = "\n".join(lines)
    if len(block) <= chunk_size:
        return [_Unit(block, is_table=True)]

    header = lines[0]
    rest = lines[1:]
    separator = ""
    if rest and _TABLE_SEPARATOR.match(rest[0]):
        separator = rest[0]
        rest = rest[1:]
    prefix = f"{header}\n{separator}" if separator else header

    units: list[_Unit] = []
    rows: list[str] = []

    def flush_rows() -> None:
        if rows:
            units.append(_Unit("\n".join([prefix, *rows]), is_table=True))
            rows.clear()

    for row in rest:
        if len(prefix) + len(row) + 2 > chunk_size:
            # 单行就超过上限：退化成普通文本切分，避免死循环
            flush_rows()
            units.extend(_Unit(piece) for piece in _segment(row, chunk_size))
            continue
        used = len(prefix) + sum(len(item) + 1 for item in rows)
        if rows and used + len(row) + 1 > chunk_size:
            flush_rows()
        rows.append(row)
    flush_rows()
    return units or [_Unit(prefix, is_table=True)]


def _segment(text: str, chunk_size: int) -> list[str]:
    pieces = [piece.strip() for piece in _SENTENCE_BOUNDARY.split(text) if piece.strip()]
    result: list[str] = []
    for piece in pieces:
        if len(piece) > chunk_size:
            result.extend(piece[i : i + chunk_size] for i in range(0, len(piece), chunk_size))
        else:
            result.append(piece)
    return result
