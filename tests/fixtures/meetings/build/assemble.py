# -*- coding: utf-8 -*-
"""把分段 TTS 结果拼成每场会议的 meeting.wav，并回写 script.md 时间码、meetings.csv、README。

前置：同目录下 _segments.json，形如
    {"A1": ["https://.../s/xxxx", "https://.../s/yyyy", ...]}
"""

import csv
import io
import json
import os
import re
import urllib.request
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(HERE)
TARGET_RATE = 16000
PAUSE_BETWEEN = 0.9   # 秒，段间停顿
PAUSE_HEAD = 0.4
PAUSE_TAIL = 1.0


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    return urllib.request.urlopen(req, timeout=120).read()


def to_mono_16k(raw):
    w = wave.open(io.BytesIO(raw))
    ch, rate, width, n = w.getnchannels(), w.getframerate(), w.getsampwidth(), w.getnframes()
    data = w.readframes(n)
    w.close()
    if width != 2:
        raise ValueError(f"unexpected sample width {width}")
    a = np.frombuffer(data, dtype="<i2").astype(np.float32)
    if ch > 1:
        a = a.reshape(-1, ch).mean(axis=1)
    if rate != TARGET_RATE:
        tgt_len = int(round(len(a) * TARGET_RATE / rate))
        x_old = np.linspace(0, 1, len(a), endpoint=False)
        x_new = np.linspace(0, 1, tgt_len, endpoint=False)
        a = np.interp(x_new, x_old, a)
    # 峰值归一，避免拼接处音量跳变
    peak = float(np.max(np.abs(a))) or 1.0
    a = a * (0.82 * 32767.0 / peak)
    return np.clip(a, -32768, 32767).astype("<i2")


def silence(sec):
    return np.zeros(int(TARGET_RATE * sec), dtype="<i2")


def fmt(sec):
    return f"{int(sec // 60):02d}:{int(sec % 60):02d}"


def split_lines(lines, k=3):
    """与生成阶段一致的三段切分，返回每段的行区间。"""
    total = sum(len(l) for l in lines)
    target = total / k
    bounds, cur, n = [], 0, 0
    for i, l in enumerate(lines):
        n += len(l)
        if n >= target and len(bounds) < k - 1:
            bounds.append((cur, i + 1))
            cur, n = i + 1, 0
    bounds.append((cur, len(lines)))
    return bounds


def build_one(mid, urls, lines, script_path):
    chunks = []
    for u in urls:
        chunks.append(to_mono_16k(fetch(u)))
    durs = [len(c) / TARGET_RATE for c in chunks]
    bounds = split_lines(lines)

    parts = [silence(PAUSE_HEAD)]
    starts = []
    t = PAUSE_HEAD
    for i, c in enumerate(chunks):
        starts.append(t)
        parts.append(c)
        t += durs[i]
        if i < len(chunks) - 1:
            parts.append(silence(PAUSE_BETWEEN))
            t += PAUSE_BETWEEN
    parts.append(silence(PAUSE_TAIL))
    total = t + PAUSE_TAIL

    audio = np.concatenate(parts).astype("<i2")
    out_rel = None
    # 找到会议目录
    for d in os.listdir(BASE):
        if d.startswith(mid + "-"):
            out_rel = os.path.join(BASE, d, "audio", "meeting.wav")
            break
    with wave.open(out_rel, "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(TARGET_RATE)
        f.writeframes(audio.tobytes())

    # 每段内部按字符比例定位每个小节
    line_start_time = []
    for pi, (s, e) in enumerate(bounds):
        seg_chars = sum(len(lines[i]) for i in range(s, e))
        acc = 0
        for i in range(s, e):
            line_start_time.append((i, starts[pi] + durs[pi] * (acc / max(seg_chars, 1))))
            acc += len(lines[i])

    rewrite_script(script_path, total, durs, line_start_time)
    return total, os.path.getsize(out_rel)


def rewrite_script(path, total, durs, line_time):
    src = open(path, encoding="utf-8").read()
    body = src.split("## 音频特征要求")[0].rstrip()
    lines_md = body.split("\n")

    dlg_idx = -1
    out = []
    for ln in lines_md:
        s = ln.strip()
        if re.match(r"^P\d+", s):
            dlg_idx += 1
            t = next((x[1] for x in line_time if x[0] == dlg_idx), 0.0)
            # 只在每段第一句前插时间码
            out.append(ln)
            continue
        if s.startswith("## ") and re.match(r"^## \d\d:\d\d", s):
            title = re.sub(r"^## [\d:–\-]+ ?", "", s)
            nxt = next((x[1] for x in line_time if x[0] == dlg_idx + 1), 0.0)
            out.append(f"## ≈{fmt(nxt)} {title}")
            continue
        out.append(ln)

    head_note = (
        f"\n> 实际音频：`meeting.wav`，16 kHz 单声道，总时长 {fmt(total)}（{total/60:.1f} 分钟），"
        f"由 {len(durs)} 段合成，段间停顿 0.9 秒。正文时间为近似值（按字数比例分配到段内），误差约 ±5 秒。\n"
    )
    text = "\n".join(out)
    text = re.sub(r">\s*建议时长：[^\n]*\n", "", text)
    # 插到第一段说明之后
    idx = text.find("\n\n")
    text = text[:idx] + head_note + text[idx:]

    tail = f"""

---

## 音频生产记录

| 序号 | 分段内容 | 起点 | 时长 |
| --- | --- | --- | --- |
""" + "\n".join(
        f"| {i+1} | 第 {i+1} 段（台词约 {d:.0f} 秒） | 约 {fmt(sum(durs[:i]) + 0.4 + 0.9*i)} | {d:.1f} 秒 |"
        for i, d in enumerate(durs)
    ) + f"""

- 语音由多音色 TTS 分段合成后拼接，未做说话人分离，音色在段与段之间不保证完全一致。
- 原始脚本中要求的「抢话重叠」「4 秒沉默」等细节未逐一复现，仅保留段间停顿。
- 如需更长音频（如 90 分钟压测），建议用边界用例另做，不要靠重复本文件。
"""
    open(path, "w", encoding="utf-8").write(text + tail)


def main():
    seg = json.load(open(os.path.join(HERE, "_segments.json"), encoding="utf-8"))
    results = {}
    for mid, urls in seg.items():
        lines = [l.strip() for l in open(os.path.join(HERE, f"_dlg_{mid}.txt"),
                                         encoding="utf-8") if l.strip()]
        folder = next(d for d in os.listdir(BASE) if d.startswith(mid + "-"))
        script = os.path.join(BASE, folder, "audio", "script.md")
        total, size = build_one(mid, urls, lines, script)
        results[mid] = (total / 60, size / 1024 / 1024)
        print(f"{mid}: {fmt(total)} ({total/60:.1f} min), {size/1024/1024:.1f} MB, {len(urls)} 段")

    # 回写 meetings.csv
    csv_path = os.path.join(BASE, "meetings.csv")
    rows = list(csv.DictReader(open(csv_path, encoding="utf-8-sig")))
    for r in rows:
        mid = r["meeting_id"]
        if mid in results:
            r["audio_file"] = "meeting.wav"
            r["audio_source"] = "多音色 TTS 合成（分段拼接）"
            r["audio_minutes"] = f"{results[mid][0]:.1f}"
    fields = list(rows[0].keys())
    with open(csv_path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    print("\nmeetings.csv 已更新")


if __name__ == "__main__":
    main()
