"""全局关键字搜索（`docs/api.md 4.14`）。

跨「会议 / 会议记录 / 纪要 / 资料 / 任务」做一次 ILIKE 检索，按类型分组返回命中
与各类型总数。只检索当前用户自己的数据；不依赖向量检索，纯关键字子串匹配，
用于顶部命令面板（Ctrl K）的即时搜索。
"""

from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import ColumnElement, func, or_, select
from sqlalchemy.orm import Session

from app.models.material import MeetingMaterial
from app.models.meeting import Meeting
from app.models.minutes import MeetingMinutes
from app.models.record import MeetingRecord
from app.models.task import PersonalTask
from app.schemas.search import SearchCounts, SearchHit, SearchResult

# 片段半径：命中关键词前后各保留的字符数
SNIPPET_RADIUS = 36
CLOSED_TASK_STATUSES = ("completed", "cancelled")

_MEETING_STATUS_LABELS = {"scheduled": "已排期", "archived": "已归档"}
_TASK_STATUS_LABELS = {"todo": "待办", "in_progress": "进行中"}
_RECORD_TYPE_LABELS = {"transcript": "语音转写", "imported": "导入内容"}


def escape_like(keyword: str) -> str:
    """把用户输入里的 LIKE 通配符转义，避免 `%`/`_` 被当作模式。"""
    return keyword.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _pattern(keyword: str) -> str:
    return f"%{escape_like(keyword)}%"


def _match(column, keyword: str) -> ColumnElement[bool]:
    return column.ilike(_pattern(keyword), escape="\\")


def _flatten(text: str) -> str:
    return " ".join(text.split())


def build_snippet(text: str | None, keyword: str) -> str | None:
    """截取命中关键词前后的正文片段；未命中关键词时取开头一段。"""
    if not text:
        return None
    flat = _flatten(text)
    if not flat:
        return None
    index = flat.lower().find(keyword.lower())
    if index < 0:
        clipped = flat[: SNIPPET_RADIUS * 2]
        return f"{clipped}…" if len(flat) > len(clipped) else clipped
    start = max(index - SNIPPET_RADIUS, 0)
    end = min(index + len(keyword) + SNIPPET_RADIUS, len(flat))
    prefix = "…" if start > 0 else ""
    suffix = "…" if end < len(flat) else ""
    return f"{prefix}{flat[start:end]}{suffix}"


def _fmt_datetime(value: datetime | None) -> str | None:
    if value is None:
        return None
    try:
        return value.astimezone().strftime("%Y-%m-%d %H:%M")
    except ValueError:  # 无时区信息的库（如 SQLite）直接格式化
        return value.strftime("%Y-%m-%d %H:%M")


def _fmt_date(value: date | None) -> str | None:
    return value.strftime("%Y-%m-%d") if value else None


def _search_meetings(
    db: Session, user_id: str, keyword: str, limit: int
) -> tuple[list[SearchHit], int]:
    condition = or_(_match(Meeting.title, keyword), _match(Meeting.topic, keyword))
    base = select(Meeting).where(Meeting.user_id == user_id, condition)
    total = int(db.execute(select(func.count()).select_from(base.subquery())).scalar_one())
    rows = (
        db.execute(
            base.order_by(Meeting.meeting_time.desc().nullslast(), Meeting.created_at.desc()).limit(
                limit
            )
        )
        .scalars()
        .all()
    )
    items = [
        SearchHit(
            hit_type="meeting",
            hit_id=meeting.meeting_id,
            title=meeting.title,
            subtitle=" · ".join(
                part
                for part in (
                    _MEETING_STATUS_LABELS.get(meeting.status, meeting.status),
                    _fmt_datetime(meeting.meeting_time),
                )
                if part
            ),
            snippet=build_snippet(meeting.topic, keyword)
            if meeting.topic and keyword.lower() in meeting.topic.lower()
            else None,
            meeting_id=meeting.meeting_id,
            meeting_title=meeting.title,
            updated_at=meeting.updated_at,
        )
        for meeting in rows
    ]
    return items, total


def _search_records(
    db: Session, user_id: str, keyword: str, limit: int
) -> tuple[list[SearchHit], int]:
    base = (
        select(MeetingRecord, Meeting.title)
        .join(Meeting, Meeting.meeting_id == MeetingRecord.meeting_id)
        .where(Meeting.user_id == user_id, _match(MeetingRecord.content, keyword))
    )
    total = int(db.execute(select(func.count()).select_from(base.subquery())).scalar_one())
    rows = db.execute(base.order_by(MeetingRecord.created_at.desc()).limit(limit)).all()
    items = [
        SearchHit(
            hit_type="record",
            hit_id=record.record_id,
            title=meeting_title,
            subtitle=" · ".join(
                part
                for part in (
                    _RECORD_TYPE_LABELS.get(record.record_type, "会议记录"),
                    _fmt_datetime(record.created_at),
                )
                if part
            ),
            snippet=build_snippet(record.content, keyword),
            meeting_id=record.meeting_id,
            meeting_title=meeting_title,
            updated_at=record.updated_at,
        )
        for record, meeting_title in rows
    ]
    return items, total


def _minutes_subtitle(minutes: MeetingMinutes) -> str:
    parts = ["会议纪要", f"v{minutes.version}"]
    stamp = _fmt_datetime(minutes.updated_at)
    if stamp:
        parts.append(stamp)
    return " · ".join(parts)


def _search_minutes(
    db: Session, user_id: str, keyword: str, limit: int
) -> tuple[list[SearchHit], int]:
    base = (
        select(MeetingMinutes, Meeting.title)
        .join(Meeting, Meeting.meeting_id == MeetingMinutes.meeting_id)
        .where(Meeting.user_id == user_id, _match(MeetingMinutes.content, keyword))
    )
    total = int(db.execute(select(func.count()).select_from(base.subquery())).scalar_one())
    rows = db.execute(base.order_by(MeetingMinutes.updated_at.desc()).limit(limit)).all()
    items = [
        SearchHit(
            hit_type="minutes",
            hit_id=minutes.minutes_id,
            title=meeting_title,
            subtitle=_minutes_subtitle(minutes),
            snippet=build_snippet(minutes.content, keyword),
            meeting_id=minutes.meeting_id,
            meeting_title=meeting_title,
            updated_at=minutes.updated_at,
        )
        for minutes, meeting_title in rows
    ]
    return items, total


def _search_materials(
    db: Session, user_id: str, keyword: str, limit: int
) -> tuple[list[SearchHit], int]:
    base = (
        select(MeetingMaterial, Meeting.title)
        .join(Meeting, Meeting.meeting_id == MeetingMaterial.meeting_id)
        .where(
            MeetingMaterial.user_id == user_id,
            or_(
                _match(MeetingMaterial.file_name, keyword),
                _match(MeetingMaterial.content, keyword),
            ),
        )
    )
    total = int(db.execute(select(func.count()).select_from(base.subquery())).scalar_one())
    rows = db.execute(base.order_by(MeetingMaterial.created_at.desc()).limit(limit)).all()
    items = []
    for material, meeting_title in rows:
        # 文件名命中时不给片段，正文命中才截取上下文
        body_hit = keyword.lower() in (material.content or "").lower()
        items.append(
            SearchHit(
                hit_type="material",
                hit_id=material.material_id,
                title=material.file_name,
                subtitle=f"资料 · {meeting_title}",
                snippet=build_snippet(material.content, keyword) if body_hit else None,
                meeting_id=material.meeting_id,
                meeting_title=meeting_title,
                updated_at=material.updated_at,
            )
        )
    return items, total


def _search_tasks(
    db: Session, user_id: str, keyword: str, limit: int
) -> tuple[list[SearchHit], int]:
    base = select(PersonalTask).where(
        PersonalTask.user_id == user_id,
        PersonalTask.status.notin_(CLOSED_TASK_STATUSES),
        _match(PersonalTask.title, keyword),
    )
    total = int(db.execute(select(func.count()).select_from(base.subquery())).scalar_one())
    rows = db.execute(base.order_by(PersonalTask.updated_at.desc()).limit(limit)).scalars().all()
    items = [
        SearchHit(
            hit_type="task",
            hit_id=task.task_id,
            title=task.title,
            subtitle=" · ".join(
                part
                for part in (
                    _TASK_STATUS_LABELS.get(task.status, task.status),
                    f"截止 {_fmt_date(task.due_date)}" if task.due_date else "未设截止时间",
                )
                if part
            ),
            meeting_id=task.meeting_id,
            updated_at=task.updated_at,
        )
        for task in rows
    ]
    return items, total


def search_all(db: Session, user_id: str, keyword: str, *, limit_per_type: int = 5) -> SearchResult:
    """跨类型搜索；`limit_per_type` 只截断返回条目，counts 始终是真实总数。"""
    cleaned = keyword.strip()
    if not cleaned:
        return SearchResult(query="", returned=0, counts=SearchCounts(), items=[])

    meetings, meeting_total = _search_meetings(db, user_id, cleaned, limit_per_type)
    records, record_total = _search_records(db, user_id, cleaned, limit_per_type)
    minutes, minutes_total = _search_minutes(db, user_id, cleaned, limit_per_type)
    materials, material_total = _search_materials(db, user_id, cleaned, limit_per_type)
    tasks, task_total = _search_tasks(db, user_id, cleaned, limit_per_type)

    items = [*meetings, *records, *minutes, *materials, *tasks]
    counts = SearchCounts(
        meeting=meeting_total,
        record=record_total,
        minutes=minutes_total,
        material=material_total,
        task=task_total,
    )
    return SearchResult(query=cleaned, returned=len(items), counts=counts, items=items)
