# -*- coding: utf-8 -*-
"""生成 OpenMIND 会前素材与会中音频脚本。

用法（Windows PowerShell）：
    cd tests\\fixtures\\meetings\\build
    python main.py

输出目录：tests/fixtures/meetings/
    meetings.csv          总台账
    A1-需求评审会/materials/  5 份会前文件
    A1-需求评审会/audio/      会中音频脚本（或无逐字稿说明）
    A1-需求评审会/ground-truth.md  答案卡
"""

import csv
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import render
import content_a
import content_b
import content_b2
import content_b3
import audio_scripts
import ground_truth

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

MEETINGS = content_a.GROUP_A + [content_b.B1] + content_b2.GROUP_B2 + content_b3.GROUP_B3

# 会议元信息：编号、角色、类型、起止时间、时长、形态
META = {
    "A1": dict(id="A1", persona="产品经理", type="需求评审", common="常见",
               date="2027-01-14", start="14:00", end="16:00", minutes=120, mode="线下"),
    "A2": dict(id="A2", persona="产品经理", type="迭代排期", common="常见",
               date="2027-02-25", start="10:00", end="11:30", minutes=90, mode="线上"),
    "A3": dict(id="A3", persona="产品经理", type="指标复盘", common="常见",
               date="2027-03-09", start="10:00", end="10:30", minutes=30, mode="线上"),
    "A4": dict(id="A4", persona="产品经理", type="年度战略对齐", common="不常见",
               date="2027-01-06", start="09:30", end="11:30", minutes=120, mode="线下"),
    "A5": dict(id="A5", persona="产品经理", type="合规评审", common="不常见",
               date="2027-03-18", start="14:00", end="16:30", minutes=150, mode="线下"),
    "B1": dict(id="B1", persona="项目经理", type="项目周会", common="常见",
               date="2027-02-08", start="09:30", end="11:00", minutes=90, mode="线下"),
    "B2": dict(id="B2", persona="项目经理", type="里程碑评审", common="常见",
               date="2027-03-26", start="09:00", end="11:30", minutes=150, mode="线下"),
    "B3": dict(id="B3", persona="项目经理", type="客户汇报", common="常见",
               date="2027-03-05", start="15:00", end="16:30", minutes=90, mode="线下"),
    "B4": dict(id="B4", persona="项目经理", type="变更评审", common="不常见",
               date="2027-02-19", start="14:00", end="15:30", minutes=90, mode="线下"),
    "B5": dict(id="B5", persona="项目经理", type="结项复盘", common="不常见",
               date="2027-04-09", start="14:00", end="16:30", minutes=150, mode="线下"),
}

# 音频方案：scripted = 按脚本合成；real = 公开语料真实录音
AUDIO_PLAN = {
    "A1": "scripted", "A2": "real", "A3": "scripted", "A4": "scripted",
    "A5": "scripted", "B1": "scripted", "B2": "real", "B3": "real",
    "B4": "scripted", "B5": "scripted",
}

RENDERERS = {
    "docx": render.write_docx,
    "xlsx": render.write_xlsx,
    "pptx": render.write_pptx,
    "pdf": render.write_pdf,
    "pdf_scanned": lambda p, d: render.write_pdf(p, d, scanned=True),
    "wireframe": render.write_wireframe_pdf,
    "md": render.write_md,
}


def build():
    rows = []
    for meeting in MEETINGS:
        mid = meeting["folder"].split("-")[0]
        meta = META[mid]
        root = os.path.join(BASE, meeting["folder"])
        mat_dir = os.path.join(root, "materials")
        audio_dir = os.path.join(root, "audio")
        os.makedirs(mat_dir, exist_ok=True)
        os.makedirs(audio_dir, exist_ok=True)

        for doc in meeting["docs"]:
            path = os.path.join(mat_dir, doc["file"])
            RENDERERS[doc["kind"]](path, doc)
            print(f"  [{mid}] {doc['file']}")

        # 音频
        if AUDIO_PLAN[mid] == "scripted":
            with open(os.path.join(audio_dir, "script.md"), "w", encoding="utf-8") as f:
                f.write(audio_scripts.SCRIPTS[mid].strip() + "\n")
            audio_file = "script.md"
            audio_source = "脚本合成（TTS 或真人朗读）"
            audio_min = audio_scripts.SCRIPTS[mid].count(":")  # 占位，后面按 META 覆写
        else:
            info = audio_scripts.REAL_AUDIO[mid]
            text = (
                f"# {mid} 会中音频说明\n\n"
                f"- 素材来源：{info['source']}\n"
                f"- 建议时长：{info['minutes']} 分钟\n"
                f"- 说话人数：{info['speakers']}\n"
                f"- 处理要求：{info['note']}\n\n"
                + audio_scripts.REAL_AUDIO_README.strip() + "\n"
            )
            with open(os.path.join(audio_dir, "README.md"), "w", encoding="utf-8") as f:
                f.write(text)
            audio_file = "README.md"
            audio_source = "AISHELL-4 真实录音（CC BY-SA 4.0）"
        audio_min = meta["minutes"]

        # 答案卡
        gt = ground_truth.GT[mid].strip()
        head = (
            f"<!-- 答案卡：{mid}｜{meta['persona']}｜{meta['date']} "
            f"{meta['start']}–{meta['end']} -->\n\n"
        )
        with open(os.path.join(root, "ground-truth.md"), "w", encoding="utf-8") as f:
            f.write(head + gt + "\n")

        rows.append(dict(
            meeting_id=mid,
            persona=meta["persona"],
            meeting_name=meeting["name"],
            meeting_type=meta["type"],
            frequency=meta["common"],
            date=meta["date"],
            start_time=meta["start"],
            end_time=meta["end"],
            duration_min=meta["minutes"],
            mode=meta["mode"],
            folder=meeting["folder"],
            material_count=len(meeting["docs"]),
            audio_file=audio_file,
            audio_source=audio_source,
            audio_minutes=audio_min,
        ))
        print(f"[{mid}] 完成 {len(meeting['docs'])} 份素材")

    # 台账
    csv_path = os.path.join(BASE, "meetings.csv")
    fields = ["meeting_id", "persona", "meeting_name", "meeting_type", "frequency",
              "date", "start_time", "end_time", "duration_min", "mode", "folder",
              "material_count", "audio_file", "audio_source", "audio_minutes"]
    with open(csv_path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

    total = sum(r["material_count"] for r in rows)
    print(f"\n总计：{len(rows)} 场会议，{total} 份会前文件")
    return rows


if __name__ == "__main__":
    build()
