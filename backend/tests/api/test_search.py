from datetime import date

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.repositories import minutes_repository, task_repository

REGISTER = "/api/v1/auth/register"
MEETINGS = "/api/v1/meetings"
SEARCH = "/api/v1/search"

PASSWORD = "secret123"


def _register(client: TestClient, name: str = "alice") -> tuple[dict[str, str], str]:
    data = client.post(REGISTER, json={"name": name, "password": PASSWORD}).json()["data"]
    return {"Authorization": f"Bearer {data['access_token']}"}, data["user"]["user_id"]


def _auth(client: TestClient, name: str = "alice") -> dict[str, str]:
    return _register(client, name)[0]


def _meeting(client: TestClient, headers: dict[str, str], title: str, **extra) -> dict:
    payload: dict[str, object] = {"title": title}
    payload.update(extra)
    response = client.post(MEETINGS, json=payload, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()["data"]


def _record(client: TestClient, headers: dict[str, str], meeting_id: str, content: str) -> dict:
    response = client.post(
        f"/api/v1/meetings/{meeting_id}/records",
        json={"content": content},
        headers=headers,
    )
    assert response.status_code == 201, response.text
    return response.json()["data"]


def _material(
    client: TestClient, headers: dict[str, str], meeting_id: str, name: str, body: str
) -> dict:
    response = client.post(
        f"/api/v1/meetings/{meeting_id}/materials",
        files={"file": (name, body.encode(), "text/plain")},
        headers=headers,
    )
    assert response.status_code == 201, response.text
    return response.json()["data"]


def _search(client: TestClient, headers: dict[str, str], q: str, **params) -> dict:
    response = client.get(SEARCH, params={"q": q, **params}, headers=headers)
    assert response.status_code == 200, response.text
    return response.json()["data"]


def test_requires_auth(client: TestClient) -> None:
    assert client.get(SEARCH, params={"q": "预算"}).status_code == 401


def test_empty_keyword_rejected(client: TestClient) -> None:
    response = client.get(SEARCH, params={"q": ""}, headers=_auth(client))
    assert response.status_code == 422
    assert response.json()["error_code"] == "VALIDATION_ERROR"


def test_matches_meeting_title_and_topic(client: TestClient) -> None:
    headers = _auth(client)
    _meeting(client, headers, "Q3 预算评审会", topic="成本口径")
    _meeting(client, headers, "项目周会", topic="讨论年度预算分配")
    _meeting(client, headers, "无关会议")

    data = _search(client, headers, "预算")

    assert data["counts"]["meeting"] == 2
    titles = [item["title"] for item in data["items"] if item["hit_type"] == "meeting"]
    assert titles == ["项目周会", "Q3 预算评审会"]
    # 命中主题的会议给出片段，命中标题的不给
    by_title = {item["title"]: item for item in data["items"] if item["hit_type"] == "meeting"}
    assert by_title["项目周会"]["snippet"] == "讨论年度预算分配"
    assert by_title["Q3 预算评审会"]["snippet"] is None
    assert by_title["Q3 预算评审会"]["meeting_id"] is not None


def test_matches_record_content_with_context(client: TestClient) -> None:
    headers = _auth(client)
    meeting = _meeting(client, headers, "需求评审")
    _record(client, headers, meeting["meeting_id"], "前端确认本周交付登录页")
    _record(client, headers, meeting["meeting_id"], "后端需要补充预算审批接口")

    data = _search(client, headers, "预算")

    records = [item for item in data["items"] if item["hit_type"] == "record"]
    assert data["counts"]["record"] == 1
    assert len(records) == 1
    assert records[0]["title"] == "需求评审"
    assert records[0]["meeting_id"] == meeting["meeting_id"]
    assert "预算审批接口" in (records[0]["snippet"] or "")


def test_matches_minutes_material_and_task(client: TestClient, db_session: Session) -> None:
    headers, user_id = _register(client)
    meeting = _meeting(client, headers, "季度复盘")
    _material(client, headers, meeting["meeting_id"], "plan.txt", "上线计划与预算拆分")
    minutes_repository.create(
        db_session,
        minutes_id="min_1",
        meeting_id=meeting["meeting_id"],
        content="## 结论\n预算缩减 10%",
        source_record_ids=[],
    )
    task_repository.create(
        db_session,
        task_id="tsk_1",
        user_id=user_id,
        meeting_id=None,
        action_id=None,
        title="补预算明细表",
        due_date=date(2026, 12, 31),
        status="todo",
    )

    data = _search(client, headers, "预算")

    assert data["counts"]["minutes"] == 1
    assert data["counts"]["material"] == 1
    assert data["counts"]["task"] == 1
    minutes_hit = next(item for item in data["items"] if item["hit_type"] == "minutes")
    assert minutes_hit["meeting_title"] == "季度复盘"
    assert "预算缩减" in (minutes_hit["snippet"] or "")
    material_hit = next(item for item in data["items"] if item["hit_type"] == "material")
    assert material_hit["title"] == "plan.txt"
    assert "预算拆分" in (material_hit["snippet"] or "")
    task_hit = next(item for item in data["items"] if item["hit_type"] == "task")
    assert task_hit["title"] == "补预算明细表"
    assert "截止 2026-12-31" in (task_hit["subtitle"] or "")


def test_material_matches_file_name(client: TestClient) -> None:
    headers = _auth(client)
    meeting = _meeting(client, headers, "投标准备")
    _material(client, headers, meeting["meeting_id"], "预算清单.txt", "与关键字无关的正文")

    data = _search(client, headers, "预算清单")

    materials = [item for item in data["items"] if item["hit_type"] == "material"]
    assert len(materials) == 1
    assert materials[0]["snippet"] is None


def test_excludes_closed_tasks(client: TestClient, db_session: Session) -> None:
    headers, user_id = _register(client)
    for index, status in enumerate(("todo", "in_progress", "completed", "cancelled")):
        task_repository.create(
            db_session,
            task_id=f"tsk_{index}",
            user_id=user_id,
            meeting_id=None,
            action_id=None,
            title=f"预算任务 {index}",
            due_date=None,
            status=status,
        )

    data = _search(client, headers, "预算任务")

    assert data["counts"]["task"] == 2
    assert {item["hit_id"] for item in data["items"]} == {"tsk_0", "tsk_1"}


def test_isolates_other_users(client: TestClient) -> None:
    alice = _auth(client, "alice")
    bob = _auth(client, "bob")
    alice_meeting = _meeting(client, alice, "阿丽的预算会")
    _record(client, alice, alice_meeting["meeting_id"], "预算评审通过")
    _meeting(client, bob, "小博的预算会")

    data = _search(client, bob, "预算")

    assert data["counts"]["meeting"] == 1
    assert data["counts"]["record"] == 0
    assert [item["title"] for item in data["items"]] == ["小博的预算会"]


def test_limit_truncates_items_but_not_counts(client: TestClient) -> None:
    headers = _auth(client)
    meeting = _meeting(client, headers, "复盘会")
    for index in range(4):
        _record(client, headers, meeting["meeting_id"], f"第 {index} 次讨论预算")

    data = _search(client, headers, "预算", limit=2)

    records = [item for item in data["items"] if item["hit_type"] == "record"]
    assert len(records) == 2
    assert data["counts"]["record"] == 4
    assert data["returned"] == len(data["items"])


def test_escapes_like_wildcards(client: TestClient) -> None:
    headers = _auth(client)
    _meeting(client, headers, "进度 100% 完成")
    _meeting(client, headers, "进度 1000 完成")

    data = _search(client, headers, "100%")

    assert data["counts"]["meeting"] == 1
    assert data["items"][0]["title"] == "进度 100% 完成"


def test_blank_keyword_returns_empty_result(client: TestClient) -> None:
    data = _search(client, _auth(client), "   ")

    assert data["returned"] == 0
    assert data["items"] == []
    assert sum(data["counts"].values()) == 0
