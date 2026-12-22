from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Query

from app.api.deps import CurrentUser, DbSession
from app.schemas.common import Envelope
from app.schemas.search import SearchResult
from app.services import search_service

router = APIRouter(prefix="/search", tags=["search"])


@router.get("", response_model=Envelope[SearchResult])
def search(
    db: DbSession,
    current_user: CurrentUser,
    q: Annotated[str, Query(min_length=1, max_length=100, description="关键字（子串匹配）")],
    limit: Annotated[
        int,
        Query(ge=1, le=20, description="每种类型最多返回条目数；总数见 counts"),
    ] = 5,
) -> Envelope[SearchResult]:
    """跨会议、记录、纪要、资料、任务的全局关键字搜索（仅本人数据）。"""
    result = search_service.search_all(db, current_user.user_id, q, limit_per_type=limit)
    return Envelope(data=result)
