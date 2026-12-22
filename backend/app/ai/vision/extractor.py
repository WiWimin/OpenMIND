"""从材料原文件里取出图片并归一化。

- DOCX：遍历文档的 image part（内联图、浮动图、页眉页脚图都会出现在
  `document.part.related_parts` 里），不解析 XML 锚点，因此不保证页面位置顺序。
- PDF：逐页取 `page.images`（pypdf 6.x）；扫描件通常整页就是一张大图，
  这条路不需要 PDF 栅格化依赖。
- 归一化：Pillow 统一转 RGB + 长边缩到 `vision_ocr_max_edge`，再以 JPEG 送出，
  既压请求体积也避免服务商不支持 WebP/JP2 等格式。
"""

from __future__ import annotations

import io
import logging
from dataclasses import dataclass, field
from pathlib import Path

logger = logging.getLogger(__name__)

# 低于该像素尺寸的图片基本是图标/分隔线，送去识别只是浪费
_MIN_EDGE_PX = 120

_MIME_BY_SUFFIX = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".jp2": "image/jp2",
    ".jpx": "image/jp2",
    ".tif": "image/tiff",
    ".tiff": "image/tiff",
    ".bmp": "image/bmp",
    ".gif": "image/gif",
    ".webp": "image/webp",
}


@dataclass(frozen=True)
class ExtractedImage:
    """一张待识别的图片（已归一化为 JPEG）。`index` 从 1 开始，用于正文标注。"""

    index: int
    mime: str
    data: bytes
    origin: str


@dataclass
class ImageCollection:
    images: list[ExtractedImage] = field(default_factory=list)
    # 文件里图片的总数与被跳过的数量（图标、超大图、超配额）
    found: int = 0
    skipped: int = 0


def collect_images(
    raw: bytes,
    file_name: str,
    *,
    max_images: int,
    max_image_bytes: int,
    min_image_bytes: int,
    max_edge: int,
) -> ImageCollection:
    suffix = Path(file_name).suffix.lower()
    if suffix == ".docx":
        candidates = _docx_images(raw)
    elif suffix == ".pdf":
        candidates = _pdf_images(raw)
    else:
        return ImageCollection()

    collection = ImageCollection(found=len(candidates))
    for blob in candidates:
        if len(collection.images) >= max_images:
            collection.skipped = collection.found - len(collection.images)
            break
        if len(blob) < min_image_bytes or len(blob) > max_image_bytes:
            collection.skipped += 1
            continue
        normalized = _normalize(blob, max_edge=max_edge, min_edge=_MIN_EDGE_PX)
        if normalized is None:
            collection.skipped += 1
            continue
        collection.images.append(
            ExtractedImage(
                index=len(collection.images) + 1,
                mime="image/jpeg",
                data=normalized,
                origin=suffix.lstrip("."),
            )
        )
    collection.skipped = max(collection.skipped, collection.found - len(collection.images))
    return collection


def _docx_images(raw: bytes) -> list[bytes]:
    from docx import Document
    from docx.parts.image import ImagePart

    try:
        document = Document(io.BytesIO(raw))
    except Exception:  # noqa: BLE001 - 图片是增强项，解析失败不应让材料失败
        logger.info("docx 图片提取失败，跳过图片识别")
        return []
    blobs: list[bytes] = []
    for part in document.part.related_parts.values():
        if isinstance(part, ImagePart):
            blobs.append(part.blob)
    return blobs


def _pdf_images(raw: bytes) -> list[bytes]:
    from pypdf import PdfReader

    try:
        reader = PdfReader(io.BytesIO(raw))
    except Exception:  # noqa: BLE001 - 同上，增强项失败不阻塞
        logger.info("pdf 图片提取失败，跳过图片识别")
        return []
    blobs: list[bytes] = []
    for page in reader.pages:
        try:
            for image in page.images:
                blobs.append(image.data)
        except Exception:  # noqa: BLE001 - 个别页图片流损坏时跳过该页
            logger.info("pdf 某页图片提取失败，跳过该页图片")
    return blobs


def _normalize(blob: bytes, *, max_edge: int, min_edge: int) -> bytes | None:
    """转 JPEG 并限制长边；过小、无法解码或缺 Pillow 时返回 None（跳过该图）。"""
    try:
        from PIL import Image
    except ImportError:  # pragma: no cover - requirements.txt 已固定 Pillow
        logger.warning("Pillow 不可用，跳过图片识别（请确认镜像已安装 Pillow）")
        return None

    try:
        with Image.open(io.BytesIO(blob)) as image:
            width, height = image.size
            if max(width, height) < min_edge:
                return None
            if image.mode not in ("RGB", "L"):
                image = image.convert("RGB")
            if max_edge > 0 and max(width, height) > max_edge:
                ratio = max_edge / float(max(width, height))
                image = image.resize(
                    (max(int(width * ratio), 1), max(int(height * ratio), 1)),
                    Image.Resampling.LANCZOS,
                )
            buffer = io.BytesIO()
            image.save(buffer, format="JPEG", quality=82, optimize=True)
            return buffer.getvalue()
    except Exception:  # noqa: BLE001 - 解码失败的图片直接跳过
        logger.info("图片解码失败，跳过识别")
        return None
