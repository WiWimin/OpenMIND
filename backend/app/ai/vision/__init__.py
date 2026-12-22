"""图片识别（阶段一：BYOK 多模态，见 `docs/ai-design.md 6.6`）。

职责边界：`extractor` 只负责从 PDF/DOCX 里取出图片并归一化；`client` 只负责
一次多模态转录调用；`service` 负责开关、限额、缺省模型与失败降级，并把识别
文本拼回材料正文。解析器（`ai/parsers/`）保持纯文本、不感知模型。
"""

from __future__ import annotations

from app.ai.vision.client import VisionOcrClient
from app.ai.vision.extractor import ExtractedImage, ImageCollection, collect_images
from app.ai.vision.service import augment_material_content

__all__ = [
    "ExtractedImage",
    "ImageCollection",
    "VisionOcrClient",
    "augment_material_content",
    "collect_images",
]
