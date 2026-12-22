from __future__ import annotations

import io

from docx import Document
from docx.shared import Inches
from PIL import Image

from app.ai.vision.extractor import collect_images

DEFAULTS = {
    "max_images": 8,
    "max_image_bytes": 8 * 1024 * 1024,
    "min_image_bytes": 0,
    "max_edge": 1600,
}


def _png_bytes(size: tuple[int, int] = (400, 300), color: str = "red") -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", size, color).save(buffer, format="PNG")
    return buffer.getvalue()


def _docx_with_images(count: int, size: tuple[int, int] = (400, 300)) -> bytes:
    """每张图颜色不同：python-docx 会合并字节相同的 image part，重复图只剩一个。"""
    document = Document()
    colors = ["red", "green", "blue", "yellow", "black", "purple"]
    for index in range(count):
        document.add_paragraph(f"第 {index + 1} 张图")
        png = _png_bytes(size, colors[index % len(colors)])
        document.add_picture(io.BytesIO(png), width=Inches(2))
    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def test_docx_images_are_extracted_and_normalized() -> None:
    collection = collect_images(_docx_with_images(2), "a.docx", **DEFAULTS)

    assert collection.found == 2
    assert [image.index for image in collection.images] == [1, 2]
    # 统一转 JPEG，正文按 origin 标注来源
    assert all(image.mime == "image/jpeg" for image in collection.images)
    assert all(image.origin == "docx" for image in collection.images)
    assert all(image.data[:2] == b"\xff\xd8" for image in collection.images)


def test_docx_without_images_returns_empty() -> None:
    document = Document()
    document.add_paragraph("纯文字材料")
    buffer = io.BytesIO()
    document.save(buffer)

    collection = collect_images(buffer.getvalue(), "a.docx", **DEFAULTS)

    assert collection.images == []
    assert collection.found == 0


def test_max_images_caps_and_reports_skipped() -> None:
    collection = collect_images(
        _docx_with_images(4), "a.docx", **{**DEFAULTS, "max_images": 2}
    )

    assert len(collection.images) == 2
    assert collection.found == 4
    assert collection.skipped == 2


def test_small_edge_images_are_skipped() -> None:
    """图标级图片（长边 < 120px）不送去识别。"""
    collection = collect_images(
        _docx_with_images(1, size=(40, 40)), "a.docx", **DEFAULTS
    )

    assert collection.images == []
    assert collection.skipped == 1


def test_oversized_image_is_skipped_by_byte_cap() -> None:
    collection = collect_images(
        _docx_with_images(1), "a.docx", **{**DEFAULTS, "max_image_bytes": 100}
    )

    assert collection.images == []
    assert collection.skipped == 1


def test_long_edge_is_resized_to_max_edge() -> None:
    collection = collect_images(
        _docx_with_images(1, size=(2400, 1200)),
        "a.docx",
        **{**DEFAULTS, "max_edge": 800},
    )

    assert len(collection.images) == 1
    with Image.open(io.BytesIO(collection.images[0].data)) as image:
        assert max(image.size) <= 800


def test_unsupported_suffix_returns_empty() -> None:
    collection = collect_images(b"plain", "a.txt", **DEFAULTS)

    assert collection.images == []
    assert collection.found == 0
