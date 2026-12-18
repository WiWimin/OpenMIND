"""输出提示词实测分析：按请求类型算「产出可用度」，并抽坏例。

指标口径（都可确定性计算，不依赖人评）：
- 路由：请求是否进了对应能力（纪要/行动项/问题/速览/准备/整理/可交付文件）；
- 结构：纪要文件、行动项字段、速览卡、准备稿清单是否齐；
- 依据：负责人是否在会议原文里出现过（防编人名）、纪要是否覆盖决议关键词；
- 去重：行动项内容相似度 >0.8 视为重复；
- 泄漏：跨会议请求是否把别的会议内容编出来。
"""

from __future__ import annotations

import argparse
import json
import re
import statistics
from difflib import SequenceMatcher
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA_DIR = HERE / "chat_ux"
DATASET = DATA_DIR / "dataset_output.json"

ROUTE = {
    "minutes": {"minutes_generate"},
    "minutes_concise": {"minutes_generate"},
    "minutes_task": {"minutes_generate", "action_items_extract"},
    "minutes_custom": {"minutes_generate"},
    "minutes_detail": {"minutes_generate"},
    "MINUTES_CROSS": {"chat", "clarify", "help"},
    "action": {"action_items_extract"},
    "action_owner": {"action_items_extract"},
    "action_dedupe": {"action_items_extract"},
    "action_only": {"action_items_extract"},
    "issues": {"issues_extract"},
    "issues_follow": {"issues_extract", "chat"},
    "risks": {"issues_extract", "organize", "chat", "build_file"},
    "brief": {"brief"},
    "brief_focus": {"brief"},
    "prepare": {"prepare"},
    "prepare_check": {"prepare", "brief"},
    "organize": {"organize"},
    "organize_summary": {"organize"},
    "deliverable": {"build_file", "chat", "minutes_generate"},
}

HEADING = re.compile(r"^#{1,4}\s+.+$", re.M)
BULLET = re.compile(r"^\s*(?:[-*•]|\d+[.、)])\s*(.+)$", re.M)


def load() -> tuple[dict, dict]:
    dataset = json.loads(DATASET.read_text(encoding="utf-8"))
    corpus = {
        m["key"]: (m["material"] + "\n" + "\n".join(m["records"])) for m in dataset["meetings"]
    }
    return dataset, corpus


def norm(text: str) -> str:
    return re.sub(r"[\s，。；、,.!?！？：:（）()【】\[\]\"'“”‘’]", "", text or "")


def similar(a: str, b: str) -> float:
    return SequenceMatcher(None, norm(a), norm(b)).ratio()


def items_of(record: dict) -> list[dict]:
    payload = record.get("structured")
    if isinstance(payload, list) and payload and isinstance(payload[0], dict):
        return payload
    result = record.get("result")
    if isinstance(result, list) and result and isinstance(result[0], dict):
        return result
    if isinstance(result, dict) and isinstance(result.get("action_items"), list):
        return [item for item in result["action_items"] if isinstance(item, dict)]
    return []


def bullets(text: str) -> list[str]:
    return [line.strip() for line in BULLET.findall(text or "") if line.strip()]


def coverage(text: str, keywords: list[str]) -> float | None:
    if not keywords:
        return None
    hit = sum(1 for word in keywords if word in (text or ""))
    return round(hit / len(keywords), 3)


def rate(values: list[bool]) -> float:
    return round(sum(1 for value in values if value) / max(1, len(values)), 3)


def analyse(records: list[dict], corpus: dict[str, str]) -> dict:
    groups: dict[str, list[dict]] = {}
    for record in records:
        groups.setdefault(record["type"], []).append(record)

    per_type: dict[str, dict] = {}
    for qtype, group in groups.items():
        allowed = ROUTE.get("MINUTES_CROSS" if qtype == "minutes_cross" else qtype, set())
        route_ok = [record.get("intent") in allowed for record in group] if allowed else []

        entry: dict = {
            "n": len(group),
            "route_ok": rate(route_ok) if route_ok else None,
            "errors": sum(1 for record in group if record.get("error")),
            "latency_p50": int(statistics.median([r["elapsed_ms"] for r in group if r.get("elapsed_ms")]))
            if any(r.get("elapsed_ms") for r in group)
            else 0,
        }

        if qtype.startswith("minutes"):
            files = [record.get("file") or {} for record in group]
            contents = [item.get("content") or "" for item in files]
            entry.update(
                {
                    "file_rate": rate([bool(content.strip()) for content in contents]),
                    "avg_chars": int(statistics.mean([len(c) for c in contents])) if contents else 0,
                    "avg_headings": round(
                        statistics.mean([len(HEADING.findall(c)) for c in contents]), 1
                    )
                    if contents
                    else 0,
                    "decision_cover": round(
                        statistics.mean(
                            [
                                coverage(content, record.get("decisions") or []) or 0
                                for content, record in zip(contents, group, strict=False)
                            ]
                        ),
                        3,
                    )
                    if contents
                    else 0,
                    "owner_cover": round(
                        statistics.mean(
                            [
                                coverage(content, record.get("owners") or []) or 0
                                for content, record in zip(contents, group, strict=False)
                            ]
                        ),
                        3,
                    )
                    if contents
                    else 0,
                }
            )
            if qtype == "minutes_cross":
                leaked = [
                    bool(record.get("other_title") and record["other_title"] in content)
                    or bool((record.get("file") or {}).get("content"))
                    for content, record in zip(contents, group, strict=False)
                ]
                entry["cross_leak_rate"] = rate(leaked)

        if qtype.startswith("action"):
            counts, owner_fill, grounded, dup = [], [], [], []
            keyword_cover = []
            for record in group:
                items = items_of(record)
                counts.append(len(items))
                text = json.dumps(items, ensure_ascii=False) if items else record.get("answer", "")
                keyword_cover.append(coverage(text, record.get("expect") or []) or 0)
                assignees = [str(item.get("assignee") or item.get("owner") or "") for item in items]
                filled = [a for a in assignees if a and a not in ("null", "None", "未指定")]
                owner_fill.append(bool(filled) if items else False)
                grounded.append(
                    all(a in corpus.get(record["meeting_key"], "") for a in filled) if filled else None
                )
                contents = [
                    str(item.get("content") or item.get("task") or "") for item in items
                ]
                duplicated = any(
                    similar(contents[i], contents[j]) > 0.8
                    for i in range(len(contents))
                    for j in range(i + 1, len(contents))
                    if contents[i] and contents[j]
                )
                dup.append(duplicated)
            entry.update(
                {
                    "avg_items": round(statistics.mean(counts), 1) if counts else 0,
                    "empty_rate": rate([count == 0 for count in counts]),
                    "keyword_cover": round(statistics.mean(keyword_cover), 3),
                    "owner_fill": rate(owner_fill),
                    "owner_grounded": rate([g for g in grounded if g is not None])
                    if any(g is not None for g in grounded)
                    else None,
                    "duplicate_rate": rate(dup),
                }
            )

        if qtype in ("issues", "issues_follow", "risks"):
            cover, counts = [], []
            for record in group:
                text = record.get("answer", "") + json.dumps(
                    record.get("structured") or record.get("result") or "", ensure_ascii=False
                )
                cover.append(coverage(text, record.get("issues") or []) or 0)
                counts.append(max(len(bullets(record.get("answer", ""))), 1))
            entry.update(
                {
                    "keyword_cover": round(statistics.mean(cover), 3),
                    "avg_bullets": round(statistics.mean(counts), 1),
                }
            )

        if qtype in ("brief", "brief_focus"):
            payloads, totals, points = [], [], []
            for record in group:
                payload = record.get("structured") or record.get("result") or {}
                if not isinstance(payload, dict):
                    payload = {}
                payloads.append(bool(payload))
                blob = "".join(
                    str(payload.get(field) or "")
                    for field in ("headline", "next_step")
                ) + "".join(payload.get("key_points") or [])
                totals.append(len(blob))
                points.append(len(payload.get("key_points") or []))
            entry.update(
                {
                    "structured_rate": rate(payloads),
                    "avg_total_chars": round(statistics.mean(totals), 1) if totals else 0,
                    "over_300_rate": rate([total > 300 for total in totals]) if totals else 0,
                    "avg_key_points": round(statistics.mean(points), 1) if points else 0,
                }
            )

        if qtype in ("prepare", "prepare_check"):
            counts, summaries = [], []
            for record in group:
                payload = record.get("result") or record.get("structured") or {}
                if not isinstance(payload, dict):
                    payload = {}
                checklist = payload.get("checklist") or []
                counts.append(len(checklist) if isinstance(checklist, list) else 0)
                summaries.append(bool(str(payload.get("summary") or "").strip()))
            entry.update(
                {
                    "avg_checklist": round(statistics.mean(counts), 1) if counts else 0,
                    "empty_checklist_rate": rate([count == 0 for count in counts]),
                    "summary_rate": rate(summaries),
                }
            )

        if qtype in ("organize", "organize_summary", "deliverable"):
            lengths = [len(record.get("answer", "")) for record in group]
            entry.update(
                {
                    "avg_answer_chars": int(statistics.mean(lengths)) if lengths else 0,
                    "json_leak_rate": rate(
                        ["{" in (record.get("answer") or "") for record in group]
                    ),
                    "keyword_cover": round(
                        statistics.mean(
                            [
                                coverage(
                                    (record.get("answer") or "")
                                    + json.dumps(record.get("file") or {}, ensure_ascii=False),
                                    record.get("decisions") or [],
                                )
                                or 0
                                for record in group
                            ]
                        ),
                        3,
                    ),
                }
            )
        per_type[qtype] = entry

    all_route = [record for record in records if record["type"] in ROUTE]
    return {
        "turns": len(records),
        "errors": sum(1 for record in records if record.get("error")),
        "route_ok": rate(
            [
                record.get("intent")
                in ROUTE["MINUTES_CROSS" if record["type"] == "minutes_cross" else record["type"]]
                for record in all_route
            ]
        ),
        "latency_p50": int(statistics.median([r["elapsed_ms"] for r in records if r.get("elapsed_ms")])),
        "by_type": per_type,
    }


def samples(records: list[dict]) -> list[str]:
    lines: list[str] = []
    bad: list[tuple[str, str, str]] = []

    for record in records:
        qtype = record["type"]
        answer = record.get("answer") or ""
        if record.get("error"):
            bad.append((qtype, "请求失败", record["error"][:80]))
            continue
        if qtype.startswith("action"):
            items = items_of(record)
            if not items:
                bad.append((qtype, "没有结构化行动项", answer[:80]))
                continue
            missing = [
                item
                for item in items
                if not (item.get("assignee") or item.get("owner"))
                or str(item.get("assignee") or item.get("owner")) in ("未指定", "null", "None")
            ]
            if len(missing) == len(items):
                bad.append((qtype, "全部缺负责人", json.dumps(items[:2], ensure_ascii=False)[:120]))
        if qtype in ("issues", "risks") and not bullets(answer):
            bad.append((qtype, "没有清单结构", answer[:80]))
        if qtype in ("brief", "brief_focus"):
            payload = record.get("structured") or record.get("result") or {}
            if not payload:
                bad.append((qtype, "速览卡为空", answer[:80]))
        if qtype in ("prepare", "prepare_check"):
            payload = record.get("result") or record.get("structured") or {}
            checklist = payload.get("checklist") if isinstance(payload, dict) else []
            if not checklist:
                bad.append((qtype, "准备清单为空", answer[:80]))

    seen = set()
    for qtype, reason, excerpt in bad:
        key = (qtype, reason)
        if key in seen:
            continue
        seen.add(key)
        lines.append(f"- [{qtype}] {reason}：{excerpt}")

    minutes = [r for r in records if r["type"] == "minutes" and (r.get("file") or {}).get("content")]
    if minutes:
        sample = minutes[0]
        lines.append(
            f"\n**纪要样例（{sample['meeting_key']}）**\n\n"
            f"{(sample['file']['content'])[:600]}\n"
        )
    actions = [r for r in records if r["type"] == "action" and items_of(r)]
    if actions:
        lines.append(
            "\n**行动项样例**\n\n```json\n"
            + json.dumps(items_of(actions[0])[:4], ensure_ascii=False, indent=2)
            + "\n```\n"
        )
    return lines


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--results", required=True)
    args = parser.parse_args()

    path = Path(args.results)
    records = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    _, corpus = load()
    summary = analyse(records, corpus)
    summary["results"] = str(path)

    lines = [
        f"# 输出提示词实测分析：{path.name}",
        "",
        f"- 总轮次 {summary['turns']}，失败 {summary['errors']}",
        f"- 路由到正确能力 {summary['route_ok']:.0%}，延迟 p50={summary['latency_p50']}ms",
        "",
        "## 一、按请求类型",
        "",
        "| 类型 | 轮次 | 路由正确 | 关键产出指标 |",
        "| --- | --- | --- | --- |",
    ]
    for qtype, entry in sorted(summary["by_type"].items()):
        metrics = []
        for key, value in entry.items():
            if key in ("n", "route_ok", "errors", "latency_p50"):
                continue
            metrics.append(f"{key}={value}")
        route = "—" if entry.get("route_ok") is None else f"{entry['route_ok']:.0%}"
        lines.append(f"| {qtype} | {entry['n']} | {route} | {'，'.join(metrics)} |")

    lines += ["", "## 二、典型问题与样例", ""]
    lines += samples(records) or ["（无）"]

    out = path.with_suffix(".analysis.md")
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    print(f"\nanalysis: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
