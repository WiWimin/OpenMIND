from __future__ import annotations

import pytest
from sqlalchemy.orm import Session

from app.ai.vision import service as vision_service
from app.ai.vision.client import VisionTranscription
from app.ai.vision.extractor import ExtractedImage
from app.core.config import get_settings
from app.core.exceptions import AppError
from app.repositories import material_repository, meeting_repository, user_repository
from app.schemas.model_config import ModelPurpose
from app.services import material_service, model_config_service
from tests.unit.test_vision_extractor import _docx_with_images


class _FakeConfig:
    llm_api_base = "https://test.local"
    llm_api_key = "sk-test"
    llm_model = "vision-model"


def _seed(db: Session):
    user = user_repository.create(db, user_id="usr_v", name="alice", password_hash="x")
    meeting = meeting_repository.create(
        db,
        meeting_id="mtg_v",
        user_id=user.user_id,
        title="周会",
        topic=None,
        meeting_time=None,
    )
    material = material_repository.create(
        db,
        material_id="mat_v",
        meeting_id=meeting.meeting_id,
        user_id=user.user_id,
        file_name="a.docx",
        material_type="docx",
        source=None,
        storage_key="materials/mat_v.docx",
    )
    return material


def _stub_config(monkeypatch: pytest.MonkeyPatch, seen: list[dict] | None = None) -> None:
    def fake_config(db, user_id, *, purpose=None, model_override=None, **kwargs):
        if seen is not None:
            seen.append({"purpose": purpose, "model_override": model_override})
        return _FakeConfig()

    monkeypatch.setattr(model_config_service, "resolve_model_config", fake_config)


def _augment(db: Session, *, raw: bytes, content: str = "正文"):
    return vision_service.augment_material_content(
        db, "usr_v", content=content, raw=raw, file_name="a.docx"
    )


@pytest.fixture(autouse=True)
def _vision_settings(monkeypatch: pytest.MonkeyPatch) -> None:
    """默认打开开关，并把小图阈值降到 0——测试用的纯色 PNG 只有几百字节。"""
    settings = get_settings()
    monkeypatch.setattr(settings, "vision_ocr_enabled", True)
    monkeypatch.setattr(settings, "vision_ocr_min_image_bytes", 0)
    monkeypatch.setattr(settings, "vision_ocr_max_images", 8)
    monkeypatch.setattr(settings, "vision_ocr_max_image_mb", 8)
    monkeypatch.setattr(settings, "vision_ocr_max_edge", 1600)
    monkeypatch.setattr(settings, "vision_ocr_model", "")


def test_disabled_returns_content_untouched(
    db_session: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(get_settings(), "vision_ocr_enabled", False)

    enriched, meta = _augment(db_session, raw=_docx_with_images(1))

    assert enriched == "正文"
    assert meta["status"] == "disabled"


def test_material_without_images_reports_no_images(
    db_session: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(get_settings(), "vision_ocr_enabled", True)

    enriched, meta = _augment(db_session, raw=b"plain", content="正文")

    assert enriched == "正文"
    assert meta["status"] == "no_images"


def test_successful_ocr_is_appended_with_block_header(
    db_session: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(get_settings(), "vision_ocr_enabled", True)
    seen: list[dict] = []
    _stub_config(monkeypatch, seen)
    monkeypatch.setattr(
        vision_service.VisionOcrClient,
        "transcribe",
        lambda self, image: VisionTranscription(f"图{image.index}的文字"),
    )

    enriched, meta = _augment(db_session, raw=_docx_with_images(2), content="正文")

    assert enriched.startswith("正文")
    assert "【图片 1（docx）】\n图1的文字" in enriched
    assert "【图片 2（docx）】\n图2的文字" in enriched
    assert meta == {
        "status": "ok",
        "found": 2,
        "recognized": 2,
        "skipped": 0,
        "error": None,
        "truncated": 0,
    }
    # 用途模型按 vision 解析，服务端未强制指定模型时不覆盖
    assert seen == [{"purpose": ModelPurpose.vision, "model_override": None}]


def test_truncated_transcript_is_counted(
    db_session: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    """模型输出撞到 max_tokens 时正文仍写入，但 meta 记 truncated 供前端提示。"""
    _stub_config(monkeypatch)
    monkeypatch.setattr(
        vision_service.VisionOcrClient,
        "transcribe",
        lambda self, image: VisionTranscription("前半段…", truncated=True),
    )

    enriched, meta = _augment(db_session, raw=_docx_with_images(1), content="正文")

    assert "前半段…" in enriched
    assert meta["recognized"] == 1
    assert meta["truncated"] == 1


def test_partial_failure_keeps_successful_blocks(
    db_session: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(get_settings(), "vision_ocr_enabled", True)
    _stub_config(monkeypatch)

    def transcribe(self, image: ExtractedImage) -> VisionTranscription:
        if image.index == 1:
            raise AppError("MODEL_TIMEOUT", "模型超时", http_status=504)
        return VisionTranscription("第二张")

    monkeypatch.setattr(vision_service.VisionOcrClient, "transcribe", transcribe)

    enriched, meta = _augment(db_session, raw=_docx_with_images(2))

    assert "【图片 2（docx）】\n第二张" in enriched
    assert "图片 1" not in enriched
    assert meta["status"] == "partial"
    assert meta["recognized"] == 1
    assert meta["error"] == "MODEL_TIMEOUT"


def test_all_failed_keeps_original_content(
    db_session: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(get_settings(), "vision_ocr_enabled", True)
    _stub_config(monkeypatch)

    def boom(self, image: ExtractedImage) -> str:
        raise AppError("MODEL_RATE_LIMITED", "限流", http_status=429)

    monkeypatch.setattr(vision_service.VisionOcrClient, "transcribe", boom)

    enriched, meta = _augment(db_session, raw=_docx_with_images(1), content="正文")

    assert enriched == "正文"
    assert meta["status"] == "failed"
    assert meta["error"] == "MODEL_RATE_LIMITED"


def test_missing_model_config_degrades_to_not_configured(
    db_session: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(get_settings(), "vision_ocr_enabled", True)

    def no_config(*args, **kwargs):
        raise AppError("MODEL_CONFIG_REQUIRED", "未配置模型", http_status=400)

    monkeypatch.setattr(model_config_service, "resolve_model_config", no_config)

    enriched, meta = _augment(db_session, raw=_docx_with_images(1), content="正文")

    assert enriched == "正文"
    assert meta["status"] == "not_configured"
    assert meta["error"] == "MODEL_CONFIG_REQUIRED"


def test_empty_user_config_skips_calls_entirely(
    db_session: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    """未自备且禁止全局回退：不发任何请求，直接 not_configured。"""

    class _Empty:
        llm_api_base = ""
        llm_api_key = ""
        llm_model = ""

    monkeypatch.setattr(
        model_config_service, "resolve_model_config", lambda *a, **k: _Empty()
    )
    called: list[int] = []
    monkeypatch.setattr(
        vision_service.VisionOcrClient,
        "transcribe",
        lambda self, image: called.append(image.index) or VisionTranscription(""),
    )

    enriched, meta = _augment(db_session, raw=_docx_with_images(1), content="正文")

    assert enriched == "正文"
    assert meta["status"] == "not_configured"
    assert called == []


def test_runtime_model_config_required_counts_as_not_configured(
    db_session: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    """配置在调用期失效时，全部图片都报 MODEL_CONFIG_REQUIRED 仍归为未配置。"""
    _stub_config(monkeypatch)

    def boom(self, image: ExtractedImage) -> str:
        raise AppError("MODEL_CONFIG_REQUIRED", "未配置模型", http_status=400)

    monkeypatch.setattr(vision_service.VisionOcrClient, "transcribe", boom)

    enriched, meta = _augment(db_session, raw=_docx_with_images(1), content="正文")

    assert enriched == "正文"
    assert meta["status"] == "not_configured"


def test_unexpected_error_is_contained(
    db_session: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(get_settings(), "vision_ocr_enabled", True)
    _stub_config(monkeypatch)

    def boom(self, image: ExtractedImage) -> str:
        raise RuntimeError("network down")

    monkeypatch.setattr(vision_service.VisionOcrClient, "transcribe", boom)

    enriched, meta = _augment(db_session, raw=_docx_with_images(1), content="正文")

    assert enriched == "正文"
    assert meta["status"] == "failed"
    assert meta["error"] == "INTERNAL_ERROR"


def test_empty_transcript_is_not_appended(
    db_session: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    """模型判定无文字（哨兵 <EMPTY>）时不写块，也不计为已识别。"""
    monkeypatch.setattr(get_settings(), "vision_ocr_enabled", True)
    _stub_config(monkeypatch)
    monkeypatch.setattr(
        vision_service.VisionOcrClient, "transcribe", lambda self, image: VisionTranscription("")
    )

    enriched, meta = _augment(db_session, raw=_docx_with_images(1), content="正文")

    assert enriched == "正文"
    assert meta["status"] == "ok"
    assert meta["recognized"] == 0


def test_clean_transcript_strips_sentinel_and_fence() -> None:
    from app.ai.vision.client import clean_transcript

    assert clean_transcript("<EMPTY>") == ""
    assert clean_transcript("  <EMPTY>\n") == ""
    assert clean_transcript("```markdown\n| a |\n| --- |\n```").strip() == "| a |\n| --- |"


def test_process_material_records_parse_meta_and_ocr_text(
    db_session: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    """端到端：材料处理把识别文本写入 content 与 parse_meta。"""
    monkeypatch.setattr(get_settings(), "vision_ocr_enabled", True)
    _stub_config(monkeypatch)
    monkeypatch.setattr(
        vision_service.VisionOcrClient,
        "transcribe",
        lambda self, image: VisionTranscription("表格里的数字"),
    )
    material = _seed(db_session)

    material_service._process_material(
        db_session, material, _docx_with_images(1), "a.docx"
    )
    db_session.refresh(material)

    assert material.processing_status == "processed"
    assert "【图片 1（docx）】" in (material.content or "")
    assert "表格里的数字" in (material.content or "")
    assert material.parse_meta == {
        "vision_ocr": {
            "status": "ok",
            "found": 1,
            "recognized": 1,
            "skipped": 0,
            "error": None,
            "truncated": 0,
        }
    }


def test_process_material_never_fails_on_vision_error(
    db_session: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    """取图阶段抛异常时材料仍按纯文本 `processed`，不因增强项失败。"""
    monkeypatch.setattr(get_settings(), "vision_ocr_enabled", True)

    def crash(*args, **kwargs):
        raise RuntimeError("extractor exploded")

    monkeypatch.setattr(vision_service, "collect_images", crash)
    material = _seed(db_session)

    material_service._process_material(
        db_session, material, _docx_with_images(1), "a.docx"
    )
    db_session.refresh(material)

    assert material.processing_status == "processed"
    assert "正文" not in (material.content or "")


def test_material_read_exposes_parse_meta() -> None:
    from app.schemas.material import MaterialRead

    assert "parse_meta" in MaterialRead.model_fields


