"""图片识别编排：开关 → 取图 → 额度与模型校验 → 逐图转录 → 拼回正文。

失败策略（`docs/ai-design.md 6.6`）：
- 图片识别是**增强项**，任何一步失败都不得让材料处理失败；
- 未配置模型 → `not_configured`，材料照常按纯文本处理；
- 部分图片失败 → `partial`，成功部分仍写入正文；
- 全部失败 → `failed`，正文保持原文，`error` 记录最后一次错误码供排查。
"""

from __future__ import annotations

import logging
from dataclasses import asdict, dataclass

from sqlalchemy.orm import Session

from app.ai.vision.client import VisionOcrClient
from app.ai.vision.extractor import collect_images
from app.core.config import get_settings
from app.core.exceptions import AppError
from app.schemas.model_config import ModelPurpose
from app.services import model_config_service

logger = logging.getLogger(__name__)

# 正文里的图片块标题，问答/纪要据此知道这段内容来自图片
_BLOCK_HEADER = "【图片 {index}（{origin}）】"


@dataclass
class VisionOcrOutcome:
    """材料解析元信息里 `vision_ocr` 的内容，前端据此提示「已识别 N 张图片」。"""

    status: str = "disabled"
    found: int = 0
    recognized: int = 0
    skipped: int = 0
    error: str | None = None
    # 因输出 token 上限被截断的图片数（内容不完整，供前端提示）
    truncated: int = 0

    def as_meta(self) -> dict[str, object]:
        return asdict(self)


def augment_material_content(
    db: Session,
    user_id: str,
    *,
    content: str,
    raw: bytes,
    file_name: str,
) -> tuple[str, dict[str, object]]:
    """返回 (增强后的正文, `parse_meta.vision_ocr`)。"""
    settings = get_settings()
    if not settings.vision_ocr_enabled:
        return content, VisionOcrOutcome(status="disabled").as_meta()

    collection = collect_images(
        raw,
        file_name,
        max_images=max(settings.vision_ocr_max_images, 0),
        max_image_bytes=settings.vision_ocr_max_image_mb * 1024 * 1024,
        min_image_bytes=settings.vision_ocr_min_image_bytes,
        max_edge=settings.vision_ocr_max_edge,
    )
    if not collection.images:
        return content, VisionOcrOutcome(
            status="no_images", found=collection.found, skipped=collection.skipped
        ).as_meta()

    try:
        config = model_config_service.resolve_model_config(
            db,
            user_id,
            purpose=ModelPurpose.vision,
            model_override=settings.vision_ocr_model or None,
        )
    except AppError as exc:
        logger.info("图片识别跳过：模型配置不可用 %s", exc.error_code)
        return content, VisionOcrOutcome(
            status="not_configured",
            found=collection.found,
            skipped=collection.skipped,
            error=exc.error_code,
        ).as_meta()

    # 解析结果可能为空串（用户未自备且禁止全局回退）：此时不发请求，直接降级
    if not (config.llm_api_base and config.llm_api_key and config.llm_model):
        logger.info("图片识别跳过：用户未配置模型且无全局回退 user=%s", user_id)
        return content, VisionOcrOutcome(
            status="not_configured",
            found=collection.found,
            skipped=collection.skipped,
            error="MODEL_CONFIG_REQUIRED",
        ).as_meta()

    client = VisionOcrClient(
        api_base=config.llm_api_base,
        api_key=config.llm_api_key,
        model=config.llm_model,
        max_tokens=settings.vision_ocr_max_tokens or None,
    )

    blocks: list[str] = []
    failures: list[str] = []
    truncated = 0
    for image in collection.images:
        try:
            result = client.transcribe(image)
        except AppError as exc:
            logger.warning(
                "图片识别失败 material=%s image=%s code=%s",
                file_name,
                image.index,
                exc.error_code,
            )
            failures.append(exc.error_code)
            continue
        except Exception:  # noqa: BLE001 - 兜底：异常不阻塞材料处理
            logger.exception("图片识别出现未预期异常 material=%s image=%s", file_name, image.index)
            failures.append("INTERNAL_ERROR")
            continue
        if result.truncated:
            truncated += 1
            logger.info("图片转录因输出上限截断 material=%s image=%s", file_name, image.index)
        if result.text:
            header = _BLOCK_HEADER.format(index=image.index, origin=image.origin)
            blocks.append(f"{header}\n{result.text}")

    recognized = len(blocks)
    if failures and recognized == 0:
        # 配置在调用期才失效（如密钥被清除）时，语义上仍是「未配置」
        status = (
            "not_configured"
            if all(code == "MODEL_CONFIG_REQUIRED" for code in failures)
            else "failed"
        )
    elif failures:
        status = "partial"
    else:
        status = "ok"

    outcome = VisionOcrOutcome(
        status=status,
        found=collection.found,
        recognized=recognized,
        skipped=collection.skipped,
        error=failures[-1] if failures else None,
        truncated=truncated,
    )
    if not blocks:
        return content, outcome.as_meta()

    appended = "\n\n".join(["", *blocks])
    return f"{content}{appended}" if content.strip() else "\n".join(blocks), outcome.as_meta()
