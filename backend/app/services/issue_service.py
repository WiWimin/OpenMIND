from __future__ import annotations

from sqlalchemy.orm import Session

from app.ai import audit
from app.ai.extraction import IssueCandidate, IssueExtractor
from app.core.exceptions import AppError, resource_not_found
from app.models.issue import OpenIssue
from app.models.record import MeetingRecord
from app.repositories import issue_repository
from app.schemas.issue import IssueCreate, IssueStatus, IssueUpdate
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

_STATUS_OPEN = "open"
_STATUS_RESOLVED = "resolved"
_STATUS_CANCELLED = "cancelled"

# 模型常把「没有下一步」写成字符串，统一按缺失处理
_NULL_TOKENS = {"", "null", "none", "n/a", "无", "未指定", "待定", "未知", "-"}

_ALLOWED_TRANSITIONS: dict[str, set[str]] = {
    _STATUS_OPEN: {_STATUS_RESOLVED, _STATUS_CANCELLED},
    _STATUS_RESOLVED: set(),
    _STATUS_CANCELLED: set(),
}


def extract_candidates(transcripts: list[str], config: ModelConfig) -> list[IssueCandidate]:
    return IssueExtractor(build_llm_client(config)).extract(transcripts)


def _source_record_id(
    records: list[MeetingRecord], candidate: IssueCandidate
) -> str | None:
    valid_ids = {record.record_id for record in records}
    if candidate.source_record_id is None:
        return records[0].record_id if len(records) == 1 else None
    if candidate.source_record_id in valid_ids:
        return candidate.source_record_id
    return None


def _clean_candidates(candidates: list[IssueCandidate]) -> list[IssueCandidate]:
    """抽取结果收口：去重、去空、描述收敛到一句话。

    实测同一场会里「深色模式未定」会被拆成 2–3 条近似问题，前端问题列表和
    纪要「待确认」小节都会重复，因此在落库前做一次归一化去重。
    """
    cleaned: list[IssueCandidate] = []
    seen: list[str] = []
    for candidate in candidates:
        description = (candidate.description or "").strip(" 　。；;，,")
        if not description:
            continue
        key = "".join(description.split())
        if any(
            key == other or (len(key) >= 6 and (key in other or other in key))
            for other in seen
        ):
            continue
        cleaned.append(
            candidate.model_copy(
                update={
                    "description": description[:80],
                    "follow_up": _clean_follow_up(candidate.follow_up),
                }
            )
        )
        seen.append(key)
    return cleaned


def _clean_follow_up(value: str | None) -> str | None:
    text = (value or "").strip(" 　。；;，,")
    if text.lower() in _NULL_TOKENS:
        return None
    return text[:30] or None

def extract_issues(
    db: Session, *, meeting_id: str, user_id: str, record_ids: list[str]
) -> list[OpenIssue]:
    meeting_service.get_mutable_meeting(db, meeting_id, user_id)
    records = gather_records(db, meeting_id, record_ids)
    transcripts = build_transcripts(records)
    config = resolve_model_config(db, user_id, purpose=ModelPurpose.extraction)
    with ai_audit_service.audit_call(
        db,
        user_id=user_id,
        scene="extract_issues",
        model=config.llm_model,
        provider=audit.provider_host(config.llm_api_base),
    ):
        candidates = extract_candidates(transcripts, config)
    candidates = _clean_candidates(candidates)
    issues: list[OpenIssue] = []
    for candidate in candidates:
        issues.append(
            issue_repository.create(
                db,
                issue_id=new_id("iss"),
                meeting_id=meeting_id,
                description=candidate.description,
                follow_up=candidate.follow_up,
                source_record_id=_source_record_id(records, candidate),
                status=_STATUS_OPEN,
            )
        )
    return issues


def create_issue(
    db: Session, *, meeting_id: str, user_id: str, payload: IssueCreate
) -> OpenIssue:
    """手工新建问题（本地工作区导入）；来源记录留空，状态固定 open。"""
    meeting_service.get_mutable_meeting(db, meeting_id, user_id)
    if payload.client_op_id:
        existing = issue_repository.get_by_client_op_id(db, payload.client_op_id)
        if existing is not None:
            if existing.meeting_id != meeting_id:
                raise resource_not_found("问题")
            sync_support.ensure_same_payload(
                {
                    "description": existing.description,
                    "follow_up": existing.follow_up,
                },
                {"description": payload.description, "follow_up": payload.follow_up},
            )
            return existing
    return issue_repository.create(
        db,
        issue_id=new_id("iss"),
        meeting_id=meeting_id,
        description=payload.description,
        follow_up=payload.follow_up,
        source_record_id=None,
        status=_STATUS_OPEN,
        client_op_id=payload.client_op_id,
    )


def list_issues(
    db: Session, *, meeting_id: str, user_id: str, page: int, page_size: int
) -> tuple[list[OpenIssue], int]:
    meeting_service.get_owned_meeting(db, meeting_id, user_id)
    return paginate_by(
        issue_repository.list_by_meeting,
        issue_repository.count_by_meeting,
        db,
        meeting_id,
        page=page,
        page_size=page_size,
    )


def get_owned_issue(db: Session, issue_id: str, user_id: str) -> OpenIssue:
    issue = issue_repository.get_owned(db, issue_id, user_id)
    if issue is None:
        raise resource_not_found("问题")
    return issue


def update_issue(
    db: Session, issue_id: str, user_id: str, payload: IssueUpdate
) -> OpenIssue:
    issue = get_owned_issue(db, issue_id, user_id)
    meeting_service.get_mutable_meeting(db, issue.meeting_id, user_id)
    # 乐观锁：本地同步回写前校验远端未被修改，避免覆盖他人修改
    sync_support.ensure_unmodified(
        issue.updated_at, payload.expected_updated_at, label="问题"
    )
    data = payload.model_dump(exclude_unset=True, exclude={"expected_updated_at"})
    if data.get("description") is not None:
        issue.description = data["description"]
    if "follow_up" in data:
        issue.follow_up = data["follow_up"]
    if data.get("status") is not None:
        target = IssueStatus(data["status"]).value
        if target != issue.status and target not in _ALLOWED_TRANSITIONS.get(
            issue.status, set()
        ):
            raise AppError(
                "BUSINESS_RULE_VIOLATION",
                f"不允许的状态流转：{issue.status} → {target}",
                http_status=409,
            )
        issue.status = target
    return issue_repository.update(db, issue)
