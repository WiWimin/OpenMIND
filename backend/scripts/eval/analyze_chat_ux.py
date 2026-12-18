"""分析两页问答实测结果：按意图/题型交叉统计，并抽取典型坏例。

用法：
    python scripts/eval/analyze_chat_ux.py --results scripts/eval/chat_ux/out/results-xxx.jsonl
"""
from __future__ import annotations

import argparse
import json
import statistics
from collections import defaultdict
from pathlib import Path

REFUSAL_MARKERS = ("无法确认", "没有找到", "证据不足", "无法判断", "未提及", "资料中没有", "没有相关")


def is_refusal(text: str) -> bool:
    return any(marker in text for marker in REFUSAL_MARKERS)


def hit(record: dict) -> bool | None:
    expect = record.get("expect") or []
    if not expect:
        return None
    answer = record.get("answer") or ""
    return any(token in answer for token in expect)


def pct(numerator: int, denominator: int) -> str:
    return f"{numerator / denominator * 100:.0f}%" if denominator else "-"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--results", required=True)
    parser.add_argument("--out", default="")
    args = parser.parse_args()

    path = Path(args.results)
    records = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    ok = [r for r in records if not r.get("error")]
    answerable = [r for r in ok if r.get("answerable")]
    unanswerable = [r for r in ok if not r.get("answerable")]
    lines: list[str] = []
    add = lines.append

    add(f"# 实测明细分析：{path.name}")
    add("")
    add(f"- 总轮次 {len(records)}，失败 {len(records) - len(ok)}")
    lat = [r["elapsed_ms"] for r in ok if r.get("elapsed_ms")]
    add(f"- 延迟 p50={int(statistics.median(lat))}ms，p95={int(statistics.quantiles(lat, n=20)[18])}ms")
    add(
        f"- 可答题关键信息命中 {pct(sum(1 for r in answerable if hit(r) is True), sum(1 for r in answerable if hit(r) is not None))}"
        f"，误拒答 {pct(sum(1 for r in answerable if is_refusal(r.get('answer') or '')), len(answerable))}"
    )
    add(
        f"- 不可答题正确拒答 {pct(sum(1 for r in unanswerable if is_refusal(r.get('answer') or '')), len(unanswerable))}"
        f"，返回来源比例 {pct(sum(1 for r in ok if r.get('sources')), len(ok))}"
    )
    add("")

    add("## 一、按意图看回答质量")
    add("")
    add("| 意图 | 轮次 | 误拒答(可答) | 关键信息命中 | 无来源 | 均延迟 |")
    add("| --- | --- | --- | --- | --- | --- |")
    by_intent: dict[str, list[dict]] = defaultdict(list)
    for record in ok:
        by_intent[record.get("intent") or "unknown"].append(record)
    for intent, group in sorted(by_intent.items(), key=lambda item: -len(item[1])):
        ans = [r for r in group if r.get("answerable")]
        hits = [hit(r) for r in group if hit(r) is not None]
        latency = [r["elapsed_ms"] for r in group if r.get("elapsed_ms")]
        add(
            f"| {intent} | {len(group)} | "
            f"{pct(sum(1 for r in ans if is_refusal(r.get('answer') or '')), len(ans))} | "
            f"{pct(sum(1 for h in hits if h), len(hits))} | "
            f"{pct(sum(1 for r in group if not r.get('sources')), len(group))} | "
            f"{int(statistics.median(latency)) if latency else '-'}ms |"
        )
    add("")

    add("## 二、按题型看回答质量")
    add("")
    add("| 题型 | 轮次 | 误拒答 | 关键信息命中 | 期望关键字示例 |")
    add("| --- | --- | --- | --- | --- |")
    by_type: dict[str, list[dict]] = defaultdict(list)
    for record in ok:
        by_type[record["type"]].append(record)
    for qtype, group in sorted(by_type.items(), key=lambda item: -len(item[1])):
        hits = [hit(r) for r in group if hit(r) is not None]
        example = next((r["expect"] for r in group if r.get("expect")), [])
        add(
            f"| {qtype} | {len(group)} | "
            f"{pct(sum(1 for r in group if is_refusal(r.get('answer') or '')), len(group))} | "
            f"{pct(sum(1 for h in hits if h), len(hits))} | {'、'.join(example[:3])} |"
        )
    add("")

    add("## 三、可答题被误拒的样本（最多 12 条）")
    add("")
    count = 0
    for record in answerable:
        if is_refusal(record.get("answer") or "") and record.get("intent") != "chat":
            count += 1
            add(
                f"- [{record['meeting_key']} {record['scene']} {record['type']} intent={record.get('intent')}] "
                f"{record['question']} → {record['answer'][:120]}"
            )
            if count >= 12:
                break
    add("")

    add("## 四、假前提题的回答（前 10 条）")
    add("")
    for record in [r for r in ok if r["type"] == "false_premise"][:10]:
        add(
            f"- [{record['meeting_key']} {record['scene']}] {record['question']} → "
            f"{(record.get('answer') or '')[:160]}"
        )
    add("")

    add("## 五、不可答题仍给出来源的样本（前 10 条）")
    add("")
    for record in [r for r in unanswerable if r.get("sources") and not is_refusal(r.get("answer") or "")][:10]:
        add(
            f"- [{record['meeting_key']} {record['scene']} {record['type']}] {record['question']} → "
            f"{(record.get('answer') or '')[:160]}"
        )
    add("")

    add("## 六、来源为空但已作答的样本（前 10 条）")
    add("")
    for record in [r for r in ok if r.get("answerable") and not r.get("sources") and not is_refusal(r.get("answer") or "")][:10]:
        add(
            f"- [{record['meeting_key']} {record['scene']} intent={record.get('intent')}] {record['question']} → "
            f"{(record.get('answer') or '')[:160]}"
        )
    add("")

    add("## 七、最长回答（前 5 条）")
    add("")
    for record in sorted(ok, key=lambda r: -len(r.get("answer") or ""))[:5]:
        add(
            f"- [{record['meeting_key']} {record['scene']} {record['type']}] "
            f"{len(record.get('answer') or '')} 字：{(record.get('answer') or '')[:120]}"
        )

    text = "\n".join(lines)
    out_path = Path(args.out) if args.out else path.with_suffix(".analysis.md")
    out_path.write_text(text, encoding="utf-8")
    print(text)
    print(f"\nwritten: {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
