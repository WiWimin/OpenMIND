"""资料预处理 / 会后处理两页 AI 问答实测：真实后端跑 10 场会议 × 20 问。

设计：
- 每场会议独立用户（隔离数据，同时绕过「每用户 20 次/分钟」AI 限流）；
- 素材走生产路径：HTTP 上传资料（异步解析+向量化，轮询到 processed）→ 写入会议记录；
- 提问走生产路径：`POST /agent/turns`，`scene=preprocess` 与 `scene=minutes`
  各用独立会话（避免两页共享历史互相污染），顺序提问以触发「那…呢」类指代追问；
- 结果落 `chat_ux/out/results-<ts>.jsonl`，另出 `summary-<ts>.md`（粗指标，供人工复核）。

用法（宿主机 backend/ 目录，需后端与 worker 已启动）：
    python scripts/eval/eval_chat_ux.py                 # 全量：10 场 × 20 问 × 2 页
    python scripts/eval/eval_chat_ux.py --meetings m01,m02 --scenes minutes
    python scripts/eval/eval_chat_ux.py --concurrency 4 --tag rerun
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import statistics
import time
import uuid
from datetime import UTC, datetime
from pathlib import Path

import httpx

HERE = Path(__file__).resolve().parent
DATA_DIR = HERE / "chat_ux"
OUT_DIR = DATA_DIR / "out"
DATASET = DATA_DIR / "dataset.json"
API_BASE = "http://127.0.0.1:8000/api/v1"
PASSWORD = "UxEval!2026"
AI_LIMIT_PER_MINUTE = 18  # 官方 20，留 2 次余量
TURN_TIMEOUT_S = 180.0

REFUSAL_MARKERS = ("无法确认", "没有找到", "证据不足", "无法判断", "未提及", "资料中没有")
PENDING_MARKERS = ("是否联网检索",)


def load_dataset() -> dict:
    return json.loads(DATASET.read_text(encoding="utf-8"))


def materialize_materials(dataset: dict) -> dict[str, Path]:
    """把资料正文落成本地 .txt（后端只支持 pdf/docx/txt 解析），返回 key → 路径。"""
    target = DATA_DIR / "materials"
    target.mkdir(parents=True, exist_ok=True)
    paths: dict[str, Path] = {}
    for meeting in dataset["meetings"]:
        path = target / f"{meeting['key']}-资料.txt"
        path.write_text(meeting["material"], encoding="utf-8")
        paths[meeting["key"]] = path
    return paths


class RateGate:
    """每用户 60 秒滑动窗口限流，避免 429 打断评测。"""

    def __init__(self, limit: int) -> None:
        self.limit = limit
        self.calls: list[float] = []

    async def wait(self) -> None:
        now = time.monotonic()
        self.calls = [stamp for stamp in self.calls if now - stamp < 60.0]
        if len(self.calls) >= self.limit:
            sleep_for = 60.0 - (now - self.calls[0]) + 0.5
            if sleep_for > 0:
                await asyncio.sleep(sleep_for)
        self.calls.append(time.monotonic())


async def request_json(
    client: httpx.AsyncClient,
    method: str,
    path: str,
    *,
    token: str,
    retries: int = 3,
    **kwargs,
) -> dict:
    headers = kwargs.pop("headers", {})
    if token:
        headers["Authorization"] = f"Bearer {token}"
    last_error: str = ""
    for attempt in range(retries):
        try:
            response = await client.request(
                method, f"{API_BASE}{path}", headers=headers, **kwargs
            )
        except httpx.HTTPError as exc:  # 网络抖动重试
            last_error = f"{type(exc).__name__}: {exc}"
            await asyncio.sleep(1.5 * (attempt + 1))
            continue
        if response.status_code == 429:
            retry_after = float(response.headers.get("Retry-After", "5"))
            await asyncio.sleep(min(retry_after, 30.0))
            last_error = "429"
            continue
        if response.status_code >= 500 and attempt < retries - 1:
            last_error = f"{response.status_code}: {response.text[:200]}"
            await asyncio.sleep(1.5 * (attempt + 1))
            continue
        payload = response.json()
        if response.status_code >= 400:
            raise RuntimeError(
                f"{method} {path} -> {response.status_code} {json.dumps(payload, ensure_ascii=False)[:300]}"
            )
        return payload
    raise RuntimeError(f"{method} {path} 失败：{last_error}")


async def register_user(client: httpx.AsyncClient, key: str) -> dict:
    name = f"uxeval_{key}_{uuid.uuid4().hex[:6]}"
    payload = await request_json(
        client,
        "POST",
        "/auth/register",
        token="",
        json={"name": name, "password": PASSWORD},
    )
    token = payload["data"]["access_token"]
    # 服务端 ALLOW_GLOBAL_FALLBACK=false，评测用户需自备 LLM 配置；
    # 凭据从宿主环境变量注入，脚本不落盘、不回显。
    api_key = os.environ.get("LLM_API_KEY", "")
    if api_key:
        await request_json(
            client,
            "PUT",
            "/me/settings/model",
            token=token,
            json={
                "llm_api_base": os.environ.get("LLM_API_BASE", ""),
                "llm_api_key": api_key,
                "llm_model": os.environ.get("LLM_MODEL", ""),
            },
        )
    return {"name": name, "token": token}


async def create_meeting(client: httpx.AsyncClient, token: str, meeting: dict) -> str:
    payload = await request_json(
        client,
        "POST",
        "/meetings",
        token=token,
        json={
            "title": meeting["title"],
            "topic": meeting["topic"],
            "meeting_time": meeting["meeting_time"],
        },
    )
    return payload["data"]["meeting_id"]


async def upload_material(
    client: httpx.AsyncClient, token: str, meeting_id: str, path: Path
) -> str:
    content = path.read_bytes()
    files = {"file": (path.name, content, "text/plain")}
    payload = await request_json(
        client,
        "POST",
        f"/meetings/{meeting_id}/materials",
        token=token,
        files=files,
        data={"source": "本地评测", "material_type": "txt"},
    )
    data = payload["data"]
    if "material_id" in data:
        return data["material_id"]
    return data["job"]["resource_id"]


async def wait_material_processed(
    client: httpx.AsyncClient, token: str, material_id: str, timeout_s: float = 240.0
) -> str:
    deadline = time.monotonic() + timeout_s
    status = "pending"
    while time.monotonic() < deadline:
        payload = await request_json(
            client, "GET", f"/materials/{material_id}", token=token
        )
        status = payload["data"]["processing_status"]
        if status in ("processed", "failed"):
            return status
        await asyncio.sleep(2.0)
    return status


async def create_records(
    client: httpx.AsyncClient, token: str, meeting_id: str, records: list[str]
) -> None:
    for index, content in enumerate(records, start=1):
        await request_json(
            client,
            "POST",
            f"/meetings/{meeting_id}/records",
            token=token,
            json={
                "content": content,
                "record_type": "manual",
                "client_op_id": f"{meeting_id}-rec-{index}",
            },
        )


async def ensure_session(
    client: httpx.AsyncClient, token: str, meeting_id: str, scene: str
) -> str:
    payload = await request_json(
        client,
        "POST",
        "/agent/sessions/ensure",
        token=token,
        json={"meeting_id": meeting_id, "scene": scene},
    )
    return payload["data"]["session_id"]


async def ask_turn(
    client: httpx.AsyncClient,
    token: str,
    gate: RateGate,
    *,
    session_id: str,
    meeting_id: str,
    scene: str,
    question: str,
) -> dict:
    await gate.wait()
    started = time.monotonic()
    payload = await request_json(
        client,
        "POST",
        "/agent/turns",
        token=token,
        timeout=TURN_TIMEOUT_S,
        json={
            "session_id": session_id,
            "meeting_id": meeting_id,
            "scene": scene,
            "message": question,
            "options": {
                "mode": "plan",
                "context_scope": "current_meeting",
                "include_sources": True,
                "include_history": True,
                "include_materials": True,
            },
        },
    )
    elapsed_ms = int((time.monotonic() - started) * 1000)
    data = payload["data"]
    message = data.get("assistant_message") or {}
    meta = message.get("meta") or {}
    return {
        "answer": message.get("content") or "",
        "note": meta.get("note"),
        "kind": message.get("kind"),
        "sources": message.get("sources") or [],
        "file": message.get("file"),
        "structured": message.get("structured"),
        "insufficient_evidence": meta.get("insufficient_evidence"),
        "pending_action": data.get("pending_action"),
        "accepted": data.get("accepted"),
        "intent": (data.get("intent") or {}).get("intent"),
        "elapsed_ms": elapsed_ms,
    }


async def run_meeting(
    client: httpx.AsyncClient,
    meeting: dict,
    material_path: Path,
    scenes: list[str],
    out_path: Path,
    write_lock: asyncio.Lock,
) -> dict:
    key = meeting["key"]
    user = await register_user(client, key)
    token = user["token"]
    meeting_id = await create_meeting(client, token, meeting)
    material_id = await upload_material(client, token, meeting_id, material_path)
    material_status = await wait_material_processed(client, token, material_id)
    await create_records(client, token, meeting_id, meeting["records"])
    gate = RateGate(AI_LIMIT_PER_MINUTE)

    stats = {
        "key": key,
        "title": meeting["title"],
        "meeting_id": meeting_id,
        "material_status": material_status,
        "turns": 0,
        "errors": 0,
    }
    for scene in scenes:
        session_id = await ensure_session(client, token, meeting_id, scene)
        for question in meeting["questions"]:
            record = {
                "ts": datetime.now(UTC).isoformat(),
                "meeting_key": key,
                "meeting_title": meeting["title"],
                "scene": scene,
                "qid": question["id"],
                "type": question["type"],
                "question": question["q"],
                "answerable": question["answerable"],
                "expect": question.get("expect", []),
                "expect_note": question.get("note"),
            }
            try:
                result = await ask_turn(
                    client,
                    token,
                    gate,
                    session_id=session_id,
                    meeting_id=meeting_id,
                    scene=scene,
                    question=question["q"],
                )
                record.update(result)
            except Exception as exc:  # noqa: BLE001 — 单题失败不中断整场
                stats["errors"] += 1
                record.update({"error": f"{type(exc).__name__}: {exc}", "answer": ""})
            async with write_lock:
                with out_path.open("a", encoding="utf-8") as handle:
                    handle.write(json.dumps(record, ensure_ascii=False) + "\n")
            stats["turns"] += 1
    return stats


def summarize(records: list[dict], stats: list[dict]) -> dict:
    def is_refusal(answer: str) -> bool:
        return any(marker in answer for marker in REFUSAL_MARKERS)

    def keyword_hit(record: dict) -> bool | None:
        expect = record.get("expect") or []
        if not expect:
            return None
        answer = record.get("answer") or ""
        return any(token in answer for token in expect)

    answerable = [r for r in records if r.get("answerable")]
    unanswerable = [r for r in records if not r.get("answerable")]
    hits = [keyword_hit(r) for r in answerable]
    hits = [h for h in hits if h is not None]
    latencies = [r["elapsed_ms"] for r in records if r.get("elapsed_ms")]
    by_scene: dict[str, dict] = {}
    for scene in sorted({r["scene"] for r in records}):
        subset = [r for r in records if r["scene"] == scene]
        by_scene[scene] = {
            "turns": len(subset),
            "refusal_rate_answerable": round(
                sum(1 for r in subset if r.get("answerable") and is_refusal(r.get("answer") or ""))
                / max(1, sum(1 for r in subset if r.get("answerable"))),
                3,
            ),
            "refusal_rate_unanswerable": round(
                sum(
                    1
                    for r in subset
                    if not r.get("answerable") and is_refusal(r.get("answer") or "")
                )
                / max(1, sum(1 for r in subset if not r.get("answerable"))),
                3,
            ),
            "sources_empty_rate": round(
                sum(1 for r in subset if not r.get("sources")) / max(1, len(subset)), 3
            ),
            "errors": sum(1 for r in subset if r.get("error")),
        }
    return {
        "turns": len(records),
        "errors": sum(1 for r in records if r.get("error")),
        "materials_failed": [s["key"] for s in stats if s["material_status"] != "processed"],
        "keyword_hit_rate_answerable": round(sum(hits) / max(1, len(hits)), 3),
        "refusal_rate_answerable": round(
            sum(1 for r in answerable if is_refusal(r.get("answer") or "")) / max(1, len(answerable)),
            3,
        ),
        "refusal_rate_unanswerable": round(
            sum(1 for r in unanswerable if is_refusal(r.get("answer") or "")) / max(1, len(unanswerable)),
            3,
        ),
        "sources_empty_rate": round(
            sum(1 for r in records if not r.get("sources")) / max(1, len(records)), 3
        ),
        "latency_ms_p50": int(statistics.median(latencies)) if latencies else 0,
        "latency_ms_p95": int(statistics.quantiles(latencies, n=20)[18]) if len(latencies) > 20 else (max(latencies) if latencies else 0),
        "by_scene": by_scene,
        "by_type": {
            qtype: {
                "n": len(group),
                "keyword_hit_rate": round(
                    sum(1 for r in group if keyword_hit(r) is True)
                    / max(1, sum(1 for r in group if keyword_hit(r) is not None)),
                    3,
                )
                if any(keyword_hit(r) is not None for r in group)
                else None,
                "refusal_rate": round(
                    sum(1 for r in group if is_refusal(r.get("answer") or "")) / len(group), 3
                ),
            }
            for qtype, group in {
                t: [r for r in records if r["type"] == t] for t in {r["type"] for r in records}
            }.items()
        },
    }


async def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--meetings", default="", help="逗号分隔的会议 key，默认全部")
    parser.add_argument("--scenes", default="preprocess,minutes")
    parser.add_argument("--concurrency", type=int, default=6)
    parser.add_argument("--tag", default="")
    args = parser.parse_args()

    dataset = load_dataset()
    material_paths = materialize_materials(dataset)
    selected = [m for m in dataset["meetings"] if not args.meetings or m["key"] in args.meetings.split(",")]
    scenes = [scene for scene in args.scenes.split(",") if scene]
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S") + (f"-{args.tag}" if args.tag else "")
    out_path = OUT_DIR / f"results-{stamp}.jsonl"
    summary_path = OUT_DIR / f"summary-{stamp}.md"

    semaphore = asyncio.Semaphore(max(1, args.concurrency))
    write_lock = asyncio.Lock()

    async with httpx.AsyncClient(timeout=httpx.Timeout(120.0)) as client:
        async def guarded(meeting: dict) -> dict:
            async with semaphore:
                try:
                    result = await run_meeting(
                        client, meeting, material_paths[meeting["key"]], scenes, out_path, write_lock
                    )
                    print(f"[done] {meeting['key']} {meeting['title']} turns={result['turns']}", flush=True)
                    return result
                except Exception as exc:  # noqa: BLE001
                    print(f"[fail] {meeting['key']} {type(exc).__name__}: {exc}", flush=True)
                    return {
                        "key": meeting["key"],
                        "title": meeting["title"],
                        "material_status": "error",
                        "turns": 0,
                        "errors": 1,
                        "error": str(exc),
                    }

        stats = await asyncio.gather(*(guarded(m) for m in selected))

    records = [
        json.loads(line)
        for line in (out_path.read_text(encoding="utf-8") if out_path.exists() else "").splitlines()
        if line.strip()
    ]
    summary = summarize(records, list(stats))
    summary.update({"stamp": stamp, "scenes": scenes, "results": str(out_path)})
    summary_path.write_text(
        "# 两页 AI 问答实测汇总\n\n```json\n"
        + json.dumps(summary, ensure_ascii=False, indent=2)
        + "\n```\n",
        encoding="utf-8",
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2), flush=True)
    print(f"results: {out_path}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
