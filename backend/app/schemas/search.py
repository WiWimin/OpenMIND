from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel

HitType = Literal["meeting", "record", "minutes", "material", "task"]


class SearchHit(BaseModel):
    """一条搜索命中。`hit_type` 决定前端跳转目标与分组标题。"""

    hit_type: HitType
    hit_id: str
    title: str
    # 二级说明：会议时间/状态、记录所属会议、资料类型等
    subtitle: str | None = None
    # 正文命中片段（会议标题类命中为 None）
    snippet: str | None = None
    # 命中归属的会议：记录/纪要/资料都指向原会议，会议自身指向自己
    meeting_id: str | None = None
    meeting_title: str | None = None
    updated_at: datetime | None = None


class SearchCounts(BaseModel):
    """各类型命中总数（不受 limit 截断影响），用于分组标题展示。"""

    meeting: int = 0
    record: int = 0
    minutes: int = 0
    material: int = 0
    task: int = 0


class SearchResult(BaseModel):
    query: str
    # 本次实际返回的条目数（各类型截断后之和）
    returned: int
    counts: SearchCounts
    items: list[SearchHit]
