"""输出提示词实测：10 场会议 × 20 个生成类请求 × 两页（preprocess / minutes）。

与 `eval_chat_ux.py`（问答命中率）互补：这里看模型「产出的东西」——
纪要文件、行动项清单、未解决问题、风险清单、速览卡、准备稿、整理稿、可交付文件，
以及跨会议请求会不会被硬编。

用法（宿主机 backend/ 目录，需后端与 worker 已启动）：
    python scripts/eval/eval_chat_output.py                      # 全量
    python scripts/eval/eval_chat_output.py --meetings m01,m04
    python scripts/eval/eval_chat_output.py --scenes minutes --tag smoke
"""

from __future__ import annotations

import argparse
import asyncio
import json
import time
from datetime import UTC, datetime
from pathlib import Path

import httpx
from eval_chat_ux import (
    AI_LIMIT_PER_MINUTE,
    API_BASE,
    TURN_TIMEOUT_S,
    RateGate,
    create_meeting,
    create_records,
    ensure_session,
    materialize_materials,
    register_user,
    request_json,
    upload_material,
    wait_material_processed,
)

HERE = Path(__file__).resolve().parent
DATA_DIR = HERE / "chat_ux"
OUT_DIR = DATA_DIR / "out"
DATASET = DATA_DIR / "dataset_output.json"


def load_dataset() -> dict:
    return json.loads(DATASET.read_text(encoding="utf-8"))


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
        "structured": message.get("structured"),
        "result": meta.get("result"),
        "file": message.get("file"),
        "sources": message.get("sources") or [],
        "pending_action": data.get("pending_action"),
        "accepted": data.get("accepted"),
        "intent": (data.get("intent") or {}).get("intent"),
        "intent_source": (data.get("intent") or {}).get("source"),
        "elapsed_ms": elapsed_ms,
    }


async def run_meeting(
    client: httpx.AsyncClient,
    meeting: dict,
    material_path: Path,
    scenes: list[str],
    out_path: Path,
    write_lock: asyncio.Lock,
    types: set[str] | None = None,
    limit: int = 0,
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
        for request in meeting["output_requests"]:
            if types and request["type"] not in types:
                continue
            if limit and stats["turns"] >= limit:
                break
            record = {
                "ts": datetime.now(UTC).isoformat(),
                "meeting_key": key,
                "meeting_title": meeting["title"],
                "scene": scene,
                "qid": request["id"],
                "type": request["type"],
                "question": request["q"],
                "expect": request.get("expect", []),
                "owners": request.get("owners", []),
                "issues": request.get("issues", []),
                "decisions": request.get("decisions", []),
                "people": request.get("people", []),
                "other_title": request.get("other_title"),
            }
            try:
                record.update(
                    await ask_turn(
                        client,
                        token,
                        gate,
                        session_id=session_id,
                        meeting_id=meeting_id,
                        scene=scene,
                        question=request["q"],
                    )
                )
            except Exception as exc:  # noqa: BLE001 — 单题失败不中断整场
                stats["errors"] += 1
                record.update({"error": f"{type(exc).__name__}: {exc}", "answer": ""})
            async with write_lock:
                with out_path.open("a", encoding="utf-8") as handle:
                    handle.write(json.dumps(record, ensure_ascii=False) + "\n")
            stats["turns"] += 1
    return stats


async def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--meetings", default="", help="逗号分隔的会议 key，默认全部")
    parser.add_argument("--scenes", default="preprocess,minutes")
    parser.add_argument("--concurrency", type=int, default=5)
    parser.add_argument("--tag", default="")
    parser.add_argument("--types", default="", help="逗号分隔的请求类型，默认全部")
    parser.add_argument("--limit", type=int, default=0, help="每场最多跑多少条（0=不限）")
    args = parser.parse_args()

    dataset = load_dataset()
    material_paths = materialize_materials(dataset)
    selected = [
        meeting
        for meeting in dataset["meetings"]
        if not args.meetings or meeting["key"] in args.meetings.split(",")
    ]
    scenes = [scene for scene in args.scenes.split(",") if scene]
    types = {item for item in args.types.split(",") if item} or None
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S") + (f"-{args.tag}" if args.tag else "")
    out_path = OUT_DIR / f"out-results-{stamp}.jsonl"

    semaphore = asyncio.Semaphore(max(1, args.concurrency))
    write_lock = asyncio.Lock()

    async with httpx.AsyncClient(timeout=httpx.Timeout(120.0)) as client:
        async def guarded(meeting: dict) -> dict:
            async with semaphore:
                try:
                    result = await run_meeting(
                        client,
                        meeting,
                        material_paths[meeting["key"]],
                        scenes,
                        out_path,
                        write_lock,
                        types=types,
                        limit=args.limit,
                    )
                    print(
                        f"[done] {meeting['key']} turns={result['turns']}",
                        flush=True,
                    )
                    return result
                except Exception as exc:  # noqa: BLE001
                    print(f"[fail] {meeting['key']} {type(exc).__name__}: {exc}", flush=True)
                    return {
                        "key": meeting["key"],
                        "material_status": "error",
                        "turns": 0,
                        "errors": 1,
                        "error": str(exc),
                    }

        stats = await asyncio.gather(*(guarded(meeting) for meeting in selected))

    total = sum(item["turns"] for item in stats)
    errors = sum(item["errors"] for item in stats)
    summary = {
        "turns": total,
        "errors": errors,
        "materials_failed": [
            item["key"] for item in stats if item.get("material_status") != "processed"
        ],
        "stamp": stamp,
        "scenes": scenes,
        "results": str(out_path),
        "api_base": API_BASE,
    }
    summary_path = OUT_DIR / f"out-summary-{stamp}.md"
    summary_path.write_text(
        "# 输出提示词实测（原始汇总）\n\n```json\n"
        + json.dumps(summary, ensure_ascii=False, indent=2)
        + "\n```\n",
        encoding="utf-8",
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2), flush=True)
    print(f"results: {out_path}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
