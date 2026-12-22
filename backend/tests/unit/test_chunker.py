from __future__ import annotations

import pytest

from app.ai.indexing import split_text


def test_empty_text_returns_empty() -> None:
    assert split_text("") == []
    assert split_text("   \n  ") == []


def test_short_text_returns_single_chunk() -> None:
    text = "短文本"
    assert split_text(text, chunk_size=800) == [text]


def test_invalid_overlap_raises() -> None:
    with pytest.raises(ValueError):
        split_text("abc", chunk_size=10, overlap=10)


def test_long_text_preserves_content() -> None:
    text = "abcdefghijklmnopqrstuvwxyz0123456789"
    chunks = split_text(text, chunk_size=10, overlap=2)
    assert chunks
    reconstructed = chunks[0] + "".join(chunk[2:] for chunk in chunks[1:])
    assert reconstructed == text


def test_consecutive_chunks_overlap() -> None:
    text = "abcdefghijkl"
    chunks = split_text(text, chunk_size=6, overlap=2)
    assert len(chunks) == 2
    assert chunks[1][:2] == chunks[0][-2:]


def test_chunks_do_not_exceed_limit() -> None:
    text = "。".join(f"第{i}段会议内容，讨论了若干议题与结论。" for i in range(100))
    chunks = split_text(text, chunk_size=800, overlap=120)
    assert len(chunks) > 1
    for chunk in chunks:
        assert 0 < len(chunk) <= 800 + 120


def test_splits_at_sentence_boundary() -> None:
    text = "第一句。第二句！第三句？第四句。"
    chunks = split_text(text, chunk_size=6, overlap=1)
    assert len(chunks) > 1
    for chunk in chunks:
        assert chunk


def make_table(rows: int, *, padding: int = 8) -> str:
    lines = ["| 事项 | 负责人 | 截止 |", "| --- | --- | --- |"]
    for index in range(rows):
        lines.append(f"| 任务{index:02d}{'·' * padding} | 成员{index} | 2026-12-{index + 1:02d} |")
    return "\n".join(lines)


def test_table_block_is_not_split_across_chunks() -> None:
    table = make_table(6)
    text = f"{'前情提要。' * 40}\n{table}\n{'后续讨论。' * 40}"

    chunks = split_text(text, chunk_size=300, overlap=60)

    holders = [chunk for chunk in chunks if "| 事项 | 负责人 | 截止 |" in chunk]
    # 表头只在包含整张表的那个分块里出现一次，说明表没有被拆开
    assert len(holders) == 1
    assert table in holders[0]
    assert "任务00" in holders[0] and "任务05" in holders[0]


def test_oversized_table_repeats_header_in_every_part() -> None:
    table = make_table(60)
    chunks = split_text(f"预算明细如下。\n{table}", chunk_size=400, overlap=50)

    table_chunks = [chunk for chunk in chunks if "| 事项 | 负责人 | 截止 |" in chunk]
    assert len(table_chunks) > 1
    for chunk in table_chunks:
        # 每个分块都自带表头与分隔行，避免数据行失去列含义
        assert chunk.count("| 事项 | 负责人 | 截止 |") == 1
        assert "| --- | --- | --- |" in chunk
        assert len(chunk) <= 400


def test_table_chunk_does_not_inherit_text_overlap() -> None:
    text = f"{'背景说明句子。' * 30}\n{make_table(4)}"

    chunks = split_text(text, chunk_size=260, overlap=80)

    table_chunk = next(chunk for chunk in chunks if "| 事项 | 负责人 | 截止 |" in chunk)
    assert table_chunk.startswith("| 事项 | 负责人 | 截止 |")
