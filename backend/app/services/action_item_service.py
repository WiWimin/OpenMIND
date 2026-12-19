from __future__ import annotations

import re
from datetime import date, datetime

from sqlalchemy.orm import Session

from app.ai import audit
from app.ai.extraction import ActionItemCandidate, ActionItemExtractor
from app.core.exceptions import AppError, resource_not_found
from app.models.action_item import ActionItem
from app.models.record import MeetingRecord
from app.models.task import PersonalTask
from app.repositories import action_item_repository, task_repository
from app.schemas.action_item import ActionItemCreate, ActionItemUpdate, ConvertToTaskRequest
from app.services import ai_audit_service, meeting_service, sync_support
from app.services.extraction_support import build_transcripts, gather_records
from app.services.model_config_service import (
    ModelConfig,
    ModelPurpose,
    build_llm_client,
    resolve_model_config,
)
from app.utils.ids import new_id
from app.utils.pagination import paginate_by

_PENDING = "pending_confirmation"
_CONFIRMED = "confirmed"
_CONVERTED = "converted"


def extract_candidates(
    transcripts: list[str], config: ModelConfig
) -> list[ActionItemCandidate]:
    return ActionItemExtractor(build_llm_client(config)).extract(transcripts)


_MONTH_DAY = re.compile(r"^(\d{1,2})\s*[-/.月]\s*(\d{1,2})\s*日?$")
_CN_DATE = re.compile(r"^(\d{4})\s*年\s*(\d{1,2})\s*月\s*(\d{1,2})\s*日?$")
_PUNCT = re.compile(r"[\s，。；、,.!?！？：:（）()【】\[\]\"'“”‘’—\-]")
# 小模型习惯把「没有」写成字符串，这些值一律按缺失处理
_NULL_TOKENS = {"", "null", "none", "n/a", "na", "无", "未指定", "待定", "未知", "-"}


def _parse_date(value: str | None, *, default_year: int | None = None) -> date | None:
    """解析模型给出的日期：YYYY-MM-DD、YYYY/MM/DD、中文日期，或只给月-日。

    只给月-日时用会议年份补全（跨年场景交给用户在下游编辑，不臆造年份）。
    """
    if not value:
        return None
    text = str(value).strip()
    try:
        return date.fromisoformat(text.replace("/", "-"))
    except ValueError:
        pass
    cn = _CN_DATE.match(text)
    if cn:
        try:
            return date(int(cn.group(1)), int(cn.group(2)), int(cn.group(3)))
        except ValueError:
            return None
    md = _MONTH_DAY.match(text)
    if md and default_year:
        try:
            return date(default_year, int(md.group(1)), int(md.group(2)))
        except ValueError:
            return None
    return None


def _normalize(text: str) -> str:
    return _PUNCT.sub("", text or "")


def _clean_candidates(
    candidates: list[ActionItemCandidate],
    *,
    transcripts: list[str],
    meeting_time: datetime | None,
) -> list[ActionItemCandidate]:
    """抽取结果的确定性收口：去重、负责人回查原文、日期补年份、空内容丢弃。

    提示词只能「劝」模型别编人名；小模型实测仍有 15% 的负责人是原文没出现过的人，
    这里按「原文没有就不写负责人」统一兜底，避免把一个不存在的人推进任务列表。
    """
    corpus = "\n".join(transcripts)
    year = meeting_time.year if meeting_time else None
    cleaned: list[ActionItemCandidate] = []
    seen: list[str] = []
    for candidate in candidates:
        content = (candidate.content or "").strip(" 　。；;，,")
        if not content:
            continue
        key = _normalize(content)
        if any(
            key == other or (len(key) >= 8 and (key in other or other in key))
            for other in seen
        ):
            continue
        assignee = (candidate.assignee or "").strip(" 　：:，,。()（）")
        if assignee in _NULL_TOKENS:
            assignee = ""
        if assignee and assignee not in corpus:
            assignee = ""
        raw_due = (candidate.due_date or "").strip()
        if raw_due in _NULL_TOKENS:
            raw_due = ""
        normalized_due = _parse_date(raw_due, default_year=year)
        cleaned.append(
            candidate.model_copy(
                update={
                    "content": content,
                    "assignee": assignee or None,
                    "due_date": (
                        normalized_due.isoformat()
                        if normalized_due is not None
                        else (raw_due or None)
                    ),
                }
            )
        )
        seen.append(key)
    return cleaned


def _source_record(
    records: list[MeetingRecord], candidate: ActionItemCandidate
) -> tuple[str | None, str | None]:
    valid_ids = {record.record_id for record in records}
    source_id = candidate.source_record_id
    if source_id is None:
        source_id = records[0].record_id if len(records) == 1 else None
    elif source_id not in valid_ids:
        source_id = None
    if source_id is None:
        return None, None
    record = next(record for record in records if record.record_id == source_id)
    excerpt = candidate.source_excerpt
    if not excerpt or excerpt not in record.content:
        excerpt = record.content[:200] or None
    return source_id, excerpt


def extract_action_items(
    db: Session, *, meeting_id: str, user_id: str, record_ids: list[str]
) -> list[ActionItem]:
    meeting = meeting_service.get_mutable_meeting(db, meeting_id, user_id)
    records = gather_records(db, meeting_id, record_ids)
    transcripts = build_transcripts(records)
    config = resolve_model_config(db, user_id, purpose=ModelPurpose.extraction)
    with ai_audit_service.audit_call(
        db,
        user_id=user_id,
        scene="extract_action_items",
        model=config.llm_model,
        provider=audit.provider_host(config.llm_api_base),
    ):
        candidates = extract_candidates(transcripts, config)
    candidates = _clean_candidates(
        candidates, transcripts=transcripts, meeting_time=meeting.meeting_time
    )
    items: list[ActionItem] = []
    for candidate in candidates:
        source_record_id, source_excerpt = _source_record(records, candidate)
        items.append(
            action_item_repository.create(
                db,
                action_id=new_id("act"),
                meeting_id=meeting_id,
                content=candidate.content,
                assignee=candidate.assignee,
                due_date=_parse_date(candidate.due_date),
                source_record_id=source_record_id,
                source_excerpt=source_excerpt,
                status=_PENDING,
            )
        )
    return items


def create_action_item(
    db: Session, *, meeting_id: str, user_id: str, payload: ActionItemCreate
) -> ActionItem:
    """手工新建行动项（本地工作区导入）：状态固定待确认，仍须用户确认/转任务。"""
    meeting_service.get_mutable_meeting(db, meeting_id, user_id)
    if payload.client_op_id:
        existing = action_item_repository.get_by_client_op_id(db, payload.client_op_id)
        if existing is not None:
            if existing.meeting_id != meeting_id:
                raise resource_not_found("行动项")
            sync_support.ensure_same_payload(
                {
                    "content": existing.content,
                    "assignee": existing.assignee,
                    "due_date": existing.due_date,
                },
                {
                    "content": payload.content,
                    "assignee": payload.assignee,
                    "due_date": payload.due_date,
                },
            )
            return existing
    return action_item_repository.create(
        db,
        action_id=new_id("act"),
        meeting_id=meeting_id,
        content=payload.content,
        assignee=payload.assignee,
        due_date=payload.due_date,
        source_record_id=None,
        source_excerpt=None,
        status=_PENDING,
        client_op_id=payload.client_op_id,
    )


def list_action_items(
    db: Session, *, meeting_id: str, user_id: str, page: int, page_size: int
) -> tuple[list[ActionItem], int]:
    meeting_service.get_owned_meeting(db, meeting_id, user_id)
    return paginate_by(
        action_item_repository.list_by_meeting,
        action_item_repository.count_by_meeting,
        db,
        meeting_id,
        page=page,
        page_size=page_size,
    )


def get_owned_action_item(db: Session, action_id: str, user_id: str) -> ActionItem:
    item = action_item_repository.get_owned(db, action_id, user_id)
    if item is None:
        raise resource_not_found("行动项")
    return item


def update_action_item(
    db: Session, action_id: str, user_id: str, payload: ActionItemUpdate
) -> ActionItem:
    item = get_owned_action_item(db, action_id, user_id)
    meeting_service.get_mutable_meeting(db, item.meeting_id, user_id)
    # 乐观锁：本地同步回写前校验远端未被修改，避免覆盖他人修改
    sync_support.ensure_unmodified(
        item.updated_at, payload.expected_updated_at, label="行动项"
    )
    data = payload.model_dump(exclude_unset=True, exclude={"expected_updated_at"})
    if data.get("content") is not None:
        item.content = data["content"]
    if "assignee" in data:
        item.assignee = data["assignee"]
    if "due_date" in data:
        item.due_date = data["due_date"]
    return action_item_repository.update(db, item)


def confirm_action_item(db: Session, action_id: str, user_id: str) -> ActionItem:
    item = get_owned_action_item(db, action_id, user_id)
    meeting_service.get_mutable_meeting(db, item.meeting_id, user_id)
    if item.status == _PENDING:
        item.status = _CONFIRMED
        action_item_repository.update(db, item)
    return item


def delete_action_item(db: Session, action_id: str, user_id: str) -> None:
    item = get_owned_action_item(db, action_id, user_id)
    meeting_service.get_mutable_meeting(db, item.meeting_id, user_id)
    if item.status == _CONVERTED:
        raise AppError(
            "BUSINESS_RULE_VIOLATION",
            "已转为任务的行动项不可删除",
            http_status=409,
            details={"reason": "action_item_converted"},
        )
    action_item_repository.delete(db, item)


def convert_to_task(
    db: Session, *, action_id: str, user_id: str, payload: ConvertToTaskRequest
) -> tuple[PersonalTask, bool]:
    item = get_owned_action_item(db, action_id, user_id)
    meeting_service.get_mutable_meeting(db, item.meeting_id, user_id)
    existing = task_repository.get_by_action(db, action_id)
    if existing is not None:
        return existing, False
    if item.status != _CONFIRMED:
        raise AppError(
            "BUSINESS_RULE_VIOLATION", "仅已确认的行动项可转为任务", http_status=409
        )
    task = task_repository.create(
        db,
        task_id=new_id("tsk"),
        user_id=user_id,
        meeting_id=item.meeting_id,
        action_id=action_id,
        title=payload.title,
        due_date=payload.due_date if payload.due_date is not None else item.due_date,
        # 行动项本身不存优先级，转任务统一落 medium
        priority="medium",
    )
    item.status = _CONVERTED
    action_item_repository.update(db, item)
    return task, True
