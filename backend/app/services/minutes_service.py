from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.ai import audit
from app.ai.minutes import MinutesService
from app.core.exceptions import resource_not_found
from app.models.meeting import Meeting
from app.models.minutes import MeetingMinutes
from app.repositories import material_repository, minutes_repository
from app.schemas.minutes import MinutesGenerateRequest, MinutesTemplate, MinutesUpdate
from app.services import (
    ai_audit_service,
    meeting_service,
    meeting_template_service,
    memory_service,
    sync_support,
)
from app.services.extraction_support import gather_records
from app.services.model_config_service import (
    ModelConfig,
    ModelPurpose,
    build_llm_client,
    resolve_model_config,
)
from app.utils.ids import new_id
from app.utils.pagination import paginate_by

# 纪要模板标记的内置枚举值（custom 为套用模板清单时的标记，不在此列）
_ENUM_TEMPLATE_VALUES = {
    member.value for member in MinutesTemplate if member is not MinutesTemplate.custom
}

_STATUS_DRAFT = "draft"
_STATUS_CONFIRMED = "confirmed"
_MAX_MATERIALS = 10
_MAX_MATERIAL_CHARS = 12000

# 模型仍可能套用空白公文模板，输出「[请填写会议时间]」「[如有…请补充]」。
# 这些占位符会直接出现在纪要文件里，属于不可交付内容：整行丢弃，
# 行内占位符降级为「未提及」，保证「缺失信息明确」而不是「看起来没写完」。
_PLACEHOLDER_LINE = re.compile(
    r"^\s*[#>*\-\d.、]*\s*[\[【（(][^\]】）)]*"
    r"(请填写|请补充|待补充|此处填写|如有)[^\]】）)]*[\]】）)]\s*$"
)
_PLACEHOLDER_INLINE = re.compile(
    r"[\[【（(][^\]】）)]*(请填写|请补充|待补充|此处填写)[^\]】）)]*[\]】）)]"
)
_EMPTY_SECTION = re.compile(r"^(#{1,4}\s*)?[\d一二三四五六七八九十]+[、.]?\s*(备注|其他)\s*$")
_HEADING = re.compile(r"^\s*#{1,4}\s*\S")
# 模型生成的 Markdown 表格常多补一个空单元格（`| a | b | c | |`），
# 渲染出来会多一列空白列，这里把行尾空列收掉。
_TABLE_EMPTY_TAIL = re.compile(r"\|\s*\|(?=\s*$\n?)")


def _is_heading(line: str) -> bool:
    return bool(_HEADING.match(line))


def sanitize_minutes_text(content: str) -> str:
    """清掉纪要里的空白模板占位符、空小节与表格空列。"""
    kept: list[str] = []
    for line in (content or "").splitlines():
        if _PLACEHOLDER_LINE.match(line):
            continue
        line = _PLACEHOLDER_INLINE.sub("未提及", line)
        if line.count("|") >= 2:
            while _TABLE_EMPTY_TAIL.search(line):
                line = _TABLE_EMPTY_TAIL.sub("|", line, count=1)
        kept.append(line)
    cleaned: list[str] = []
    for index, line in enumerate(kept):
        stripped = line.strip()
        if _EMPTY_SECTION.match(stripped):
            rest = [item.strip() for item in kept[index + 1 :] if item.strip()]
            if not rest or _EMPTY_SECTION.match(rest[0]):
                continue
        if _is_heading(stripped):
            # 只有标题、没有正文的小节直接丢弃（否则气泡里会留下「## 决议事项」空壳）
            rest = [item.strip() for item in kept[index + 1 :] if item.strip()]
            if not rest or _is_heading(rest[0]):
                continue
        cleaned.append(line)
    return "\n".join(cleaned).strip()


def generate_text(
    meeting: Meeting,
    transcripts: list[str],
    config: ModelConfig,
    *,
    material_snippets: list[str] | None = None,
    marked_records: list[dict[str, str]] | None = None,
    template: str = "standard",
    memory_context: str = "",
    template_instructions: str = "",
) -> str:
    topic_parts = [meeting.title]
    if meeting.topic:
        topic_parts.append(meeting.topic)
    return MinutesService(build_llm_client(config)).generate(
        " / ".join(topic_parts),
        transcripts,
        material_snippets or [],
        marked_records or [],
        template=template,
        memory_context=memory_context,
        template_instructions=template_instructions,
    )


def _gather_materials(
    db: Session, meeting_id: str, *, enabled: bool
) -> tuple[list[str], list[str]]:
    if not enabled:
        return [], []
    snippets: list[str] = []
    material_ids: list[str] = []
    used = 0
    for material in material_repository.list_all_by_meeting(db, meeting_id):
        content = material.content or ""
        if not content:
            continue
        remaining = _MAX_MATERIAL_CHARS - used
        if remaining <= 0:
            break
        snippet = content[:remaining]
        snippets.append(snippet)
        material_ids.append(material.material_id)
        used += len(snippet)
        if len(snippet) < len(content) or len(snippets) >= _MAX_MATERIALS:
            break
    return snippets, material_ids


def generate_minutes(
    db: Session, *, meeting_id: str, user_id: str, payload: MinutesGenerateRequest
) -> MeetingMinutes:
    context = prepare_minutes_context(
        db, meeting_id=meeting_id, user_id=user_id, payload=payload
    )
    return run_minutes_generation(db, context)


@dataclass
class MinutesContext:
    """纪要生成的同步准备结果：归属校验、上下文收集与模型解析（不含 LLM 调用）。"""

    meeting: Meeting
    transcripts: list[str]
    record_ids: list[str]
    marked_records: list[dict[str, str]]
    material_snippets: list[str]
    material_ids: list[str]
    config: ModelConfig
    template: str
    memory_context: str
    template_instructions: str
    include_action_items: bool


def prepare_minutes_context(
    db: Session, *, meeting_id: str, user_id: str, payload: MinutesGenerateRequest
) -> MinutesContext:
    """同步校验与上下文收集：404 归属、400 模型未配置等在受理前同步返回。"""
    meeting = meeting_service.get_mutable_meeting(db, meeting_id, user_id)
    records = gather_records(db, meeting_id, payload.record_ids)
    transcripts = [record.content for record in records]
    record_ids = [record.record_id for record in records]
    marked_records = [
        {
            "record_id": record.record_id,
            "marker_type": record.marker_type,
            "content": record.content,
        }
        for record in records
        if record.marker_type
    ]
    material_snippets, material_ids = _gather_materials(
        db, meeting_id, enabled=payload.include_materials
    )
    config = resolve_model_config(db, user_id, purpose=ModelPurpose.minutes)
    preferred = memory_service.preferred_minutes_template(db, user_id)
    template = payload.template.value if payload.template else preferred or "standard"
    template_instructions = ""
    if payload.template_id:
        template_instructions = meeting_template_service.resolve_template_content(
            db, user_id, payload.template_id
        )
        # 套用会议模板时记录为 custom，原始内置枚举不再准确
        template = "custom"
    elif template not in _ENUM_TEMPLATE_VALUES:
        # 记忆中的默认模板指向模板清单（内置 id 或自定义 id）：注入其结构文本
        template_instructions = meeting_template_service.resolve_template_content(
            db, user_id, template
        )
        template = "custom"
    memory_context = memory_service.memory_context_for(db, user_id, "minutes")
    return MinutesContext(
        meeting=meeting,
        transcripts=transcripts,
        record_ids=record_ids,
        marked_records=marked_records,
        material_snippets=material_snippets,
        material_ids=material_ids,
        config=config,
        template=template,
        memory_context=memory_context,
        template_instructions=template_instructions,
        include_action_items=payload.include_action_items,
    )


def run_minutes_generation(
    db: Session,
    context: MinutesContext,
    *,
    progress_cb: Callable[[int], None] | None = None,
) -> MeetingMinutes:
    """LLM 生成 + 落库纪要（+ 可选行动项抽取）；失败以 `AppError` 上抛。"""
    if progress_cb:
        progress_cb(20)
    with ai_audit_service.audit_call(
        db,
        user_id=context.meeting.user_id,
        scene="minutes",
        model=context.config.llm_model,
        provider=audit.provider_host(context.config.llm_api_base),
    ):
        content = generate_text(
            context.meeting,
            context.transcripts,
            context.config,
            material_snippets=context.material_snippets,
            marked_records=context.marked_records,
            template=context.template,
            memory_context=context.memory_context,
            template_instructions=context.template_instructions,
        )
        content = sanitize_minutes_text(content) or content
    if progress_cb:
        progress_cb(70)
    minutes = minutes_repository.create(
        db,
        minutes_id=new_id("min"),
        meeting_id=context.meeting.meeting_id,
        content=content,
        source_record_ids=context.record_ids,
        source_material_ids=context.material_ids,
        template=context.template,
        status=_STATUS_DRAFT,
    )
    if context.include_action_items:
        from app.services import action_item_service

        action_item_service.extract_action_items(
            db,
            meeting_id=context.meeting.meeting_id,
            user_id=context.meeting.user_id,
            record_ids=context.record_ids,
        )
    if progress_cb:
        progress_cb(95)
    return minutes


def list_minutes(
    db: Session, *, meeting_id: str, user_id: str, page: int, page_size: int
) -> tuple[list[MeetingMinutes], int]:
    meeting_service.get_owned_meeting(db, meeting_id, user_id)
    return paginate_by(
        minutes_repository.list_by_meeting,
        minutes_repository.count_by_meeting,
        db,
        meeting_id,
        page=page,
        page_size=page_size,
    )


def get_owned_minutes(db: Session, minutes_id: str, user_id: str) -> MeetingMinutes:
    minutes = minutes_repository.get_owned(db, minutes_id, user_id)
    if minutes is None:
        raise resource_not_found("纪要")
    return minutes


def update_minutes(
    db: Session, minutes_id: str, user_id: str, payload: MinutesUpdate
) -> MeetingMinutes:
    minutes = get_owned_minutes(db, minutes_id, user_id)
    meeting_service.get_mutable_meeting(db, minutes.meeting_id, user_id)
    # 乐观锁：本地同步回写前校验纪要版本，避免覆盖他人修改
    sync_support.ensure_version(minutes.version, payload.expected_version)
    data = payload.model_dump(exclude_unset=True, exclude={"expected_version"})
    if data.get("content") is not None:
        minutes.content = data["content"]
    minutes.version += 1
    return minutes_repository.update(db, minutes)


def confirm_minutes(db: Session, minutes_id: str, user_id: str) -> MeetingMinutes:
    minutes = get_owned_minutes(db, minutes_id, user_id)
    meeting_service.get_mutable_meeting(db, minutes.meeting_id, user_id)
    if minutes.status != _STATUS_CONFIRMED:
        minutes.status = _STATUS_CONFIRMED
        minutes_repository.update(db, minutes)
    return minutes
