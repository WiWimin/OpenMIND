"""快速抽查优化后结果的关键类型输出。"""

from __future__ import annotations

import json
import sys
from pathlib import Path


def load(path: Path) -> list[dict]:
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def show(row: dict, *, limit: int = 700) -> None:
    print(f"### {row['meeting_key']} / {row['scene']} / {row['qid']} / {row['type']}")
    print(f"Q: {row['question']}")
    print(f"intent={row.get('intent')} source={row.get('intent_source')} kind={row.get('kind')}")
    file = row.get("file") or {}
    if file:
        print(f"file={file.get('filename')} chars={len(file.get('content') or '')}")
    answer = (row.get("answer") or "").strip()
    print("A:", answer[:limit].replace("\n", " ⏎ "))
    struct = row.get("structured")
    if struct:
        print("structured:", json.dumps(struct, ensure_ascii=False)[:400])
    print("-" * 80)


def main() -> None:
    path = Path(sys.argv[1])
    types = sys.argv[2].split(",")
    rows = load(path)
    for row in rows:
        if row["type"] in types:
            show(row)


if __name__ == "__main__":
    main()
