from __future__ import annotations

from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.task import PersonalTask


def create(
    db: Session,
    *,
    task_id: str,
    user_id: str,
    meeting_id: str | None,
    action_id: str | None,
    title: str,
    due_date: date | None,
    status: str = "todo",
    priority: str = "medium",
) -> PersonalTask:
    task = PersonalTask(
        task_id=task_id,
        user_id=user_id,
        meeting_id=meeting_id,
        action_id=action_id,
        title=title,
        due_date=due_date,
        status=status,
        priority=priority,
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


def get_owned(db: Session, task_id: str, user_id: str) -> PersonalTask | None:
    return db.execute(
        select(PersonalTask).where(
            PersonalTask.task_id == task_id,
            PersonalTask.user_id == user_id,
        )
    ).scalar_one_or_none()


def get_by_action(db: Session, action_id: str) -> PersonalTask | None:
    return db.execute(
        select(PersonalTask).where(PersonalTask.action_id == action_id)
    ).scalar_one_or_none()


_ACTIVE_STATUSES = ("todo", "in_progress")
_CANCELLED = "cancelled"


def exists_active_by_meeting(db: Session, meeting_id: str) -> bool:
    """会议下是否还有「进行中」的任务。

    已取消的任务对用户已不可见，已完成的任务属于历史记录，
    二者都不应继续阻塞会议删除，否则删除会议会变成死锁。
    """
    statement = (
        select(func.count())
        .select_from(PersonalTask)
        .where(
            PersonalTask.meeting_id == meeting_id,
            PersonalTask.status.in_(_ACTIVE_STATUSES),
        )
    )
    return int(db.execute(statement).scalar_one()) > 0


def release_by_meeting(db: Session, meeting_id: str) -> tuple[int, int]:
    """删会议前释放该会议下的任务，返回 (删除数, 解除关联数)。

    - 已取消任务：对用户已是「已删除」，直接物理删除，避免留下空壳行；
    - 已完成任务：保留数据，解除与会议/行动项的关联（外键指向待删对象）；
    调用前必须已用 :func:`exists_active_by_meeting` 拦下未完成任务。
    """
    tasks = list(
        db.execute(
            select(PersonalTask).where(PersonalTask.meeting_id == meeting_id)
        ).scalars()
    )
    deleted = 0
    detached = 0
    for task in tasks:
        if task.status == _CANCELLED:
            db.delete(task)
            deleted += 1
        else:
            task.meeting_id = None
            task.action_id = None
            detached += 1
    if tasks:
        db.commit()
    return deleted, detached


def list_by_user(
    db: Session, user_id: str, *, status: str | None, limit: int, offset: int
) -> list[PersonalTask]:
    statement = select(PersonalTask).where(PersonalTask.user_id == user_id)
    if status is not None:
        statement = statement.where(PersonalTask.status == status)
    statement = statement.order_by(PersonalTask.created_at.desc()).limit(limit).offset(offset)
    return list(db.execute(statement).scalars().all())


def count_by_user(db: Session, user_id: str, *, status: str | None) -> int:
    statement = (
        select(func.count()).select_from(PersonalTask).where(PersonalTask.user_id == user_id)
    )
    if status is not None:
        statement = statement.where(PersonalTask.status == status)
    return int(db.execute(statement).scalar_one())


def update(db: Session, task: PersonalTask) -> PersonalTask:
    db.commit()
    db.refresh(task)
    return task
