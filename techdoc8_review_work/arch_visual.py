# -*- coding: utf-8 -*-
"""OpenMIND 视觉化架构图：分组面板 + 少量模块标签，输出 SVG 与 draw.io。"""
from __future__ import annotations

import html
from pathlib import Path

W, H = 1600, 960
OUT = Path(r"D:\aaa用户\项目\Ai Web项目\OpenMIND\techdoc8_review_work")
SVG_PATH = OUT / "arch_visual_v3.svg"
DRAWIO_PATH = OUT / "OpenMIND-架构图-v3.drawio"

BLUE = "#3B82F6"
DARK = "#1E3A8A"
LIGHT = "#EAF2FF"
WHITE = "#FFFFFF"
GRID = "#93C5FD"

P: list[str] = []
D: list[str] = []


def e(t: str) -> str:
    return html.escape(t, quote=True)


def text(x, y, t, size, color, bold=False, anchor="start"):
    w = "700" if bold else "400"
    P.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{w}" fill="{color}" '
             f'text-anchor="{anchor}">{e(t)}</text>')


def rect(x, y, w, h, fill, stroke, sw=2, label=None, size=26, color=WHITE, bold=False):
    P.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" '
             f'stroke="{stroke}" stroke-width="{sw}"/>')
    if label is not None:
        text(x + w / 2, y + h / 2 + size * 0.34, label, size, color, bold, "middle")


def cell(x, y, w, h, fill, stroke, label, size=26, color=WHITE, bold=False):
    s = (f"rounded=0;whiteSpace=wrap;html=1;fillColor={fill};strokeColor={stroke};strokeWidth=2;"
         f"fontColor={color};fontSize={size};fontStyle={1 if bold else 0};align=center;verticalAlign=middle;")
    D.append(f'<mxCell id="n{len(D)}" value="{e(label)}" style="{s}" vertex="1" parent="1">'
             f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')


def panel(x, y, w, h, title):
    rect(x, y, w, h, WHITE, GRID, 2)
    tw = max(210, len(title) * 40 + 70)
    tab_x = x + (w - tw) / 2
    rect(tab_x, y - 27, tw, 54, WHITE, BLUE, 2, title, 34, DARK, True)
    s = (f"rounded=0;whiteSpace=wrap;html=1;fillColor={WHITE};strokeColor={BLUE};strokeWidth=2;"
         f"fontColor={DARK};fontSize=34;fontStyle=1;align=center;verticalAlign=middle;")
    D.append(f'<mxCell id="p{len(D)}" value="" style="rounded=0;whiteSpace=wrap;html=1;fillColor={WHITE};strokeColor={GRID};strokeWidth=2;" vertex="1" parent="1">'
             f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')
    D.append(f'<mxCell id="g{len(D)}" value="{e(title)}" style="{s}" vertex="1" parent="1">'
             f'<mxGeometry x="{tab_x}" y="{y - 27}" width="{tw}" height="54" as="geometry"/></mxCell>')
# ---------- 标题 ----------
rect(48, 30, 6, 40, BLUE, BLUE, 0)
text(68, 64, "OpenMIND 架构", 42, DARK, True)

# ---------- 第一排 ----------
panel(48, 130, 600, 300, "客户端")
client = ["会议", "记录", "问答", "纪要", "任务", "工作区"]
solid = {0, 1, 2, 3, 4, 5}
for i, name in enumerate(client):
    row, col = divmod(i, 3)
    x, y = 76 + col * 188, 202 + row * 104
    if i in solid:
        rect(x, y, 168, 84, BLUE, BLUE, 0, name, 26, WHITE, True)
        cell(x, y, 168, 84, BLUE, BLUE, name, 26, WHITE, True)
    else:
        rect(x, y, 168, 84, WHITE, BLUE, 2, name, 26, DARK, False)
        cell(x, y, 168, 84, WHITE, BLUE, name, 26, DARK, False)

panel(680, 130, 430, 300, "接入与编排")
access = ["API 网关", "Agent 路由", "工作流", "确认门"]
for i, name in enumerate(access):
    row, col = divmod(i, 2)
    x, y = 708 + col * 197, 202 + row * 104
    fill_solid = True
    if fill_solid:
        rect(x, y, 177, 84, BLUE, BLUE, 0, name, 26, WHITE, True)
        cell(x, y, 177, 84, BLUE, BLUE, name, 26, WHITE, True)
    else:
        rect(x, y, 177, 84, WHITE, BLUE, 2, name, 26, DARK, False)
        cell(x, y, 177, 84, WHITE, BLUE, name, 26, DARK, False)

panel(1140, 130, 412, 300, "AI 能力")
ai = ["LLM", "RAG", "Embedding", "ASR"]
for i, name in enumerate(ai):
    row, col = divmod(i, 2)
    x, y = 1168 + col * 188, 202 + row * 104
    fill_solid = True
    if fill_solid:
        rect(x, y, 168, 84, BLUE, BLUE, 0, name, 26, WHITE, True)
        cell(x, y, 168, 84, BLUE, BLUE, name, 26, WHITE, True)
    else:
        rect(x, y, 168, 84, WHITE, BLUE, 2, name, 26, DARK, False)
        cell(x, y, 168, 84, WHITE, BLUE, name, 26, DARK, False)
# ---------- 第二排 ----------
panel(48, 480, 1062, 300, "业务服务")
biz = ["会议材料", "检索问答", "纪要行动", "任务问题", "知识库", "记忆", "模板", "音频"]
for i, name in enumerate(biz):
    row, col = divmod(i, 4)
    x, y = 76 + col * 256, 552 + row * 104
    if i < 4:
        rect(x, y, 238, 84, BLUE, BLUE, 0, name, 26, WHITE, True)
        cell(x, y, 238, 84, BLUE, BLUE, name, 26, WHITE, True)
    else:
        rect(x, y, 238, 84, WHITE, BLUE, 2, name, 26, DARK, False)
        cell(x, y, 238, 84, WHITE, BLUE, name, 26, DARK, False)

panel(1140, 480, 412, 300, "数据与执行")
data = ["PostgreSQL", "pgvector", "文件", "Worker"]
for i, name in enumerate(data):
    row, col = divmod(i, 2)
    x, y = 1168 + col * 188, 552 + row * 104
    if i < 2:
        rect(x, y, 168, 84, BLUE, BLUE, 0, name, 26, WHITE, True)
        cell(x, y, 168, 84, BLUE, BLUE, name, 26, WHITE, True)
    else:
        rect(x, y, 168, 84, WHITE, BLUE, 2, name, 26, DARK, False)
        cell(x, y, 168, 84, WHITE, BLUE, name, 26, DARK, False)

# ---------- 底部 ----------
rect(48, 812, 1504, 54, BLUE, BLUE, 0, "基础设施  Docker · 本地存储 · 外部模型", 26, WHITE, True)
cell(48, 812, 1504, 54, BLUE, BLUE, "基础设施  Docker · 本地存储 · 外部模型", 26, WHITE, True)
rect(48, 880, 1504, 44, LIGHT, BLUE, 2, "MVP 闭环  会议 → 纪要 → 行动项 → 任务", 24, DARK, True)
cell(48, 880, 1504, 44, LIGHT, BLUE, "MVP 闭环  会议 → 纪要 → 行动项 → 任务", 24, DARK, True)

# ---------- 输出 ----------
svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">\n'
       f'<rect x="0" y="0" width="{W}" height="{H}" fill="{WHITE}"/>\n'
       '<g font-family="Microsoft YaHei UI, Microsoft YaHei, Segoe UI, Arial, sans-serif">\n'
       + "\n".join(P) + "\n</g>\n</svg>\n")
SVG_PATH.write_text(svg, encoding="utf-8")

D.insert(0, f'<mxCell id="title" value="OpenMIND 架构" style="text;html=1;strokeColor=none;fillColor=none;align=left;verticalAlign=middle;fontSize=42;fontColor={DARK};fontStyle=1;" vertex="1" parent="1"><mxGeometry x="68" y="30" width="420" height="48" as="geometry"/></mxCell>')
D.insert(1, f'<mxCell id="bar" value="" style="rounded=0;whiteSpace=wrap;html=1;fillColor={BLUE};strokeColor={BLUE};" vertex="1" parent="1"><mxGeometry x="48" y="30" width="6" height="40" as="geometry"/></mxCell>')

drawio = (f'<mxfile host="app.diagrams.net" modified="2026-11-16T00:00:00.000Z" agent="OpenMIND" '
          f'version="24.7.17" type="device">\n<diagram id="openmind-arch-v3" name="OpenMIND 架构">\n'
          f'<mxGraphModel dx="1600" dy="900" grid="1" gridSize="10" guides="1" tooltips="1" connect="1" '
          f'arrows="1" fold="1" page="0" pageScale="1" pageWidth="{W}" pageHeight="{H}" math="0" shadow="0">\n'
          f'<root>\n<mxCell id="0"/>\n<mxCell id="1" parent="0"/>\n'
          f'<mxCell id="bg" value="" style="rounded=0;whiteSpace=wrap;html=1;fillColor={WHITE};strokeColor=none;" vertex="1" parent="1">'
          f'<mxGeometry x="0" y="0" width="{W}" height="{H}" as="geometry"/></mxCell>\n'
          + "\n".join(D) + '\n</root>\n</mxGraphModel>\n</diagram>\n</mxfile>\n')
DRAWIO_PATH.write_text(drawio, encoding="utf-8")
print("SVG", SVG_PATH)
print("DRAWIO", DRAWIO_PATH)


