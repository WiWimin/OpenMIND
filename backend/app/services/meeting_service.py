from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import AppError, resource_not_found
from app.models.meeting import Meeting
from app.models.user import utc_now
from app.repositories import (
    action_item_repository,
    agent_repository,
    audio_repository,
    chunk_repository,
    issue_repository,
    material_repository,
    meeting_repository,
    minutes_repository,
    preparation_repository,
    record_repository,
    task_repository,
)
from app.schemas.meeting import MeetingCreate, MeetingUpdate
from app.utils import storage
from app.utils.ids import new_id
from app.utils.pagination import paginate_by

_ARCHIVED = "archived"


def get_owned_meeting(db: Session, meeting_id: str, user_id: str) -> Meeting:
    meeting = meeting_repository.get_owned(db, meeting_id, user_id)
    if meeting is None:
        raise resource_not_found("会议")
    return meeting


def get_mutable_meeting(db: Session, meeting_id: str, user_id: str) -> Meeting:
    meeting = get_owned_meeting(db, meeting_id, user_id)
    if meeting.status == _ARCHIVED:
        raise AppError(
            "BUSINESS_RULE_VIOLATION",
            "会议已归档，仅可查看",
            http_status=409,
        )
    return meeting


def list_meetings(
    db: Session,
    user_id: str,
    *,
    status: str | None,
    page: int,
    page_size: int,
) -> tuple[list[Meeting], int]:
    items, total = paginate_by(
        meeting_repository.list_by_user,
        meeting_repository.count_by_user,
        db,
        user_id,
        page=page,
        page_size=page_size,
        status=status,
    )
    # 会议卡片元信息：纪要 / 资料 / 录音 / 记录统计（分页内批量查询）
    stats = meeting_repository.card_stats(db, [m.meeting_id for m in items])
    for meeting in items:
        meta = stats.get(meeting.meeting_id)
        if not meta:
            continue
        meeting.has_minutes = bool(meta["has_minutes"])
        meeting.material_count = int(meta["material_count"])
        meeting.record_count = int(meta["record_count"])
        meeting.audio_count = int(meta["audio_count"])
    return items, total


def create_meeting(db: Session, user_id: str, payload: MeetingCreate) -> Meeting:
    return meeting_repository.create(
        db,
        meeting_id=new_id("mtg"),
        user_id=user_id,
        title=payload.title,
        topic=payload.topic,
        meeting_time=payload.meeting_time,
    )


def update_meeting(
    db: Session, meeting_id: str, user_id: str, payload: MeetingUpdate
) -> Meeting:
    meeting = get_mutable_meeting(db, meeting_id, user_id)
    data = payload.model_dump(exclude_unset=True)
    if "title" in data and data["title"] is None:
        raise AppError("VALIDATION_ERROR", "标题不能为空", http_status=422)
    for field, value in data.items():
        setattr(meeting, field, value)
    return meeting_repository.update(db, meeting)


def archive_meeting(db: Session, meeting_id: str, user_id: str) -> Meeting:
    meeting = get_owned_meeting(db, meeting_id, user_id)
    if meeting.status != _ARCHIVED:
        meeting.status = _ARCHIVED
        meeting.archived_at = utc_now()
        meeting_repository.update(db, meeting)
    return meeting


def _ensure_deletable(db: Session, meeting_id: str) -> None:
    # 只拦「未完成」的个人任务：已取消的任务对用户已不可见、
    # 已完成的任务属于历史记录，都不再阻塞删除（否则取消任务后仍删不掉会议）。
    if task_repository.exists_active_by_meeting(db, meeting_id):
        raise AppError(
            "BUSINESS_RULE_VIOLATION",
            "会议存在未完成的个人任务，请先完成或删除相关任务后再删除会议",
            http_status=409,
            details={"reason": "meeting_has_active_personal_tasks"},
        )


def delete_meeting(db: Session, meeting_id: str, user_id: str) -> None:
    meeting = get_owned_meeting(db, meeting_id, user_id)
    _ensure_deletable(db, meeting_id)

    # 任务先于行动项释放：task.action_id 引用 action_items，
    # 已取消任务物理删除、已完成任务解除关联（保留用户历史数据）。
    task_repository.release_by_meeting(db, meeting_id)


    settings = get_settings()
    for material in material_repository.list_all_by_meeting(db, meeting_id):
        storage.delete_object(settings.storage_dir, material.storage_key)

    # 音频必须先于记录删除（audio.record_id 引用 meeting_records）；
    # 同时清理主文件与实时会话的分片目录。
    for audio in audio_repository.list_all_by_meeting(db, meeting_id):
        storage.delete_object(settings.storage_dir, audio.storage_key)
        for segment in audio.segments or []:
            seq = segment.get("seq")
            if seq is not None:
                storage.delete_object(
                    settings.storage_dir,
                    f"audio/{audio.audio_id}/chunks/{seq:04d}.{audio.type}",
                )
        storage.remove_tree(settings.storage_dir, f"audio/{audio.audio_id}")
    audio_repository.delete_by_meeting(db, meeting_id)

    action_item_repository.delete_by_meeting(db, meeting_id)
    minutes_repository.delete_by_meeting(db, meeting_id)
    preparation_repository.delete_by_meeting(db, meeting_id)
    record_repository.delete_by_meeting(db, meeting_id)
    issue_repository.delete_by_meeting(db, meeting_id)
    chunk_repository.delete_by_meeting(db, meeting_id)
    material_repository.delete_by_meeting(db, meeting_id)
    agent_repository.delete_by_meeting(db, meeting_id)
    meeting_repository.delete(db, meeting)
