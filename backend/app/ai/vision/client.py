"""单张图片的多模态转录调用（OpenAI 兼容 `chat/completions`）。

复用 `LLMClient`：超时/重试、错误细分、审计、降级链、输入预检全部继承，
这里只负责组装多模态消息与清洗输出。
"""

from __future__ import annotations

import base64
from dataclasses import dataclass

from app.ai.llm import LLMClient
from app.ai.vision.extractor import ExtractedImage
from app.ai.vision.prompts import (
    EMPTY_SENTINEL,
    VISION_OCR_SYSTEM_PROMPT,
    VISION_OCR_USER_PROMPT,
)


@dataclass(frozen=True)
class VisionTranscription:
    """一次图片转录结果：文本可能因输出上限被截断（`truncated`）。"""

    text: str
    truncated: bool = False


class VisionOcrClient:
    """把一张图片转成文字；无文字时返回空字符串。"""

    scene = "vision_ocr"

    def __init__(
        self,
        *,
        api_base: str,
        api_key: str,
        model: str,
        max_tokens: int | None = None,
    ) -> None:
        self._llm = LLMClient(api_base=api_base, api_key=api_key, model=model)
        self.model = model
        # 服务商对视觉模型的 max_tokens 上限不一（如 GLM 视觉系仅允许 ≤1024），
        # 默认取场景值，可由 VISION_OCR_MAX_TOKENS 调整
        self.max_tokens = max_tokens

    def transcribe(self, image: ExtractedImage) -> VisionTranscription:
        encoded = base64.b64encode(image.data).decode("ascii")
        messages: list[dict[str, object]] = [
            {"role": "system", "content": VISION_OCR_SYSTEM_PROMPT},
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": VISION_OCR_USER_PROMPT},
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:{image.mime};base64,{encoded}"},
                    },
                ],
            },
        ]
        result = self._llm.chat(
            messages, model=self.model, scene=self.scene, max_tokens=self.max_tokens
        )
        return VisionTranscription(
            text=clean_transcript(result.text),
            truncated=result.finish_reason == "length",
        )


def clean_transcript(text: str) -> str:
    """去掉哨兵与包裹用的代码围栏，避免把模型格式残留写进材料正文。"""
    cleaned = (text or "").strip()
    if cleaned.startswith("```") and cleaned.endswith("```"):
        cleaned = cleaned.strip("`").strip()
        if "\n" in cleaned:
            first, rest = cleaned.split("\n", 1)
            if first.strip().lower() in {"markdown", "md", "text", "txt"}:
                cleaned = rest.strip()
    if cleaned.strip() == EMPTY_SENTINEL:
        return ""
    return cleaned
