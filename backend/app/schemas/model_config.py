from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, Field, field_validator


class ModelPurpose(StrEnum):
    preparation = "preparation"
    chat = "chat"
    minutes = "minutes"
    extraction = "extraction"
    # 图片识别（材料内嵌图片/扫描页转文字，阶段一 BYOK 多模态）
    vision = "vision"


class PurposeModelsWrite(BaseModel):
    models: dict[ModelPurpose, str] = Field(default_factory=dict)

    @field_validator("models")
    @classmethod
    def _validate_models(cls, value: dict[ModelPurpose, str]) -> dict[ModelPurpose, str]:
        cleaned: dict[ModelPurpose, str] = {}
        for purpose, model in value.items():
            text = model.strip()
            if not text:
                raise ValueError("用途模型名不能为空")
            if len(text) > 100:
                raise ValueError("用途模型名不能超过 100 个字符")
            cleaned[purpose] = text
        return cleaned


class ModelConfigWrite(BaseModel):
    """LLM BYOK 写入；向量模型不支持用户自备，由服务端统一配置。"""

    llm_api_base: str | None = None
    llm_api_key: str | None = None
    llm_model: str | None = None


class ModelConfigRead(BaseModel):
    llm_api_base: str
    llm_model: str
    llm_api_key_masked: str
    llm_source: str
    llm_purpose_models: dict[str, str]
    embedding_api_base: str
    embedding_model: str
    embedding_api_key_masked: str
    embedding_source: str
    embedding_dim: int
    # 保存响应专用：False 表示保存时 probe 遇 429 限流，密钥有效但未完成调用验证。
    llm_probe_verified: bool = True


class ModelConfigDeleteResult(BaseModel):
    deleted: bool = True


class ProviderModelsRead(BaseModel):
    """用户当前 LLM 服务商的可用模型清单（OpenAI 兼容 GET /models）。"""

    llm_model: str
    models: list[str] = Field(default_factory=list)
