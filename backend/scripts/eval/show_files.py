"""打印指定类型的文件全文与正文，用于人工抽检。"""

from __future__ import annotations

import json
import sys
from pathlib import Path

path = Path(sys.argv[1])
types = set(sys.argv[2].split(","))
meetings = set(sys.argv[3].split(",")) if len(sys.argv) > 3 else None
for line in path.read_text(encoding="utf-8").splitlines():
    if not line.strip():
        continue
    row = json.loads(line)
    if row["type"] not in types:
        continue
    if meetings and row["meeting_key"] not in meetings:
        continue
    print(f"### {row['meeting_key']}/{row['scene']}/{row['qid']} {row['type']}")
    file = row.get("file") or {}
    if file:
        print(f"FILE {file.get('filename')}")
        print(file.get("content") or "")
    else:
        print("(no file)")
    print("=" * 70)
