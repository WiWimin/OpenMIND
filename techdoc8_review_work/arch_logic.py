# -*- coding: utf-8 -*-
"""OpenMIND 运行架构图：按代码实际调用链与 RAG 检索链绘制。"""
from __future__ import annotations

import html
from pathlib import Path

W, H = 1600, 1010
OUT = Path(r"D:\aaa用户\项目\Ai Web项目\OpenMIND\techdoc8_review_work")
SVG_PATH = OUT / "arch_logic_v4.svg"
DRAWIO_PATH = OUT / "OpenMIND-架构图-v4.drawio"

BLUE = "#3B82F6"
DARK = "#1E3A8A"
LIGHT = "#EAF2FF"
WHITE = "#FFFFFF"
GRID = "#93C5FD"
MUTED = "#64748B"

P: list[str] = []
D: list[str] = []


def e(t: str) -> str:
    return html.escape(t, quote=True)


def text(x, y, t, size, color, bold=False, anchor="start"):
    w = "700" if bold else "400"
    P.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{w}" fill="{color}" '
             f'text-anchor="{anchor}">{e(t)}</text>')


def rect(x, y, w, h, fill, stroke, sw=2, label=None, size=24, color=WHITE, bold=False):
    P.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" '
             f'stroke="{stroke}" stroke-width="{sw}"/>')
    if label is not None:
        text(x + w / 2, y + h / 2 + size * 0.34, label, size, color, bold, "middle")


def two_line(x, y, w, h, main, sub, fill, stroke, main_color, sub_color, main_size=24):
    P.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" stroke="{stroke}" stroke-width="2"/>')
    text(x + w / 2, y + h / 2 - 4, main, main_size, main_color, True, "middle")
    text(x + w / 2, y + h / 2 + 21, sub, 15, sub_color, False, "middle")
    s = (f"rounded=0;whiteSpace=wrap;html=1;fillColor={fill};strokeColor={stroke};strokeWidth=2;"
         f"fontColor={main_color};fontSize={main_size};fontStyle=1;align=center;verticalAlign=middle;")
    D.append(f'<mxCell id="n{len(D)}" value="{e(main)}&lt;br&gt;&lt;span style=&quot;font-size:15px;color:{sub_color};&quot;&gt;{e(sub)}&lt;/span&gt;" '
             f'style="{s}" vertex="1" parent="1"><mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')


def panel(x, y, w, h, title):
    P.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{WHITE}" stroke="{GRID}" stroke-width="2"/>')
    tw = max(300, len(title) * 24 + 80)
    tab_x = x + (w - tw) / 2
    rect(tab_x, y - 27, tw, 54, WHITE, BLUE, 2, title, 24, DARK, True)
    D.append(f'<mxCell id="p{len(D)}" value="" style="rounded=0;whiteSpace=wrap;html=1;fillColor={WHITE};strokeColor={GRID};strokeWidth=2;" vertex="1" parent="1">'
             f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')
    D.append(f'<mxCell id="t{len(D)}" value="{e(title)}" style="rounded=0;whiteSpace=wrap;html=1;fillColor={WHITE};strokeColor={BLUE};strokeWidth=2;fontColor={DARK};fontSize=24;fontStyle=1;align=center;verticalAlign=middle;" vertex="1" parent="1">'
             f'<mxGeometry x="{tab_x}" y="{y - 27}" width="{tw}" height="54" as="geometry"/></mxCell>')


def chip(x, y, w, h, label, solid=True):
    if solid:
        rect(x, y, w, h, BLUE, BLUE, 0, label, 24, WHITE, True)
        s = (f"rounded=0;whiteSpace=wrap;html=1;fillColor={BLUE};strokeColor={BLUE};fontColor={WHITE};"
             f"fontSize=24;fontStyle=1;align=center;verticalAlign=middle;")
    else:
        rect(x, y, w, h, WHITE, BLUE, 2, label, 24, DARK, False)
        s = (f"rounded=0;whiteSpace=wrap;html=1;fillColor={WHITE};strokeColor={BLUE};fontColor={DARK};"
             f"fontSize=24;align=center;verticalAlign=middle;")
    D.append(f'<mxCell id="m{len(D)}" value="{e(label)}" style="{s}" vertex="1" parent="1">'
             f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')


def arrow_v(x, y1, y2):
    P.append(f'<line x1="{x}" y1="{y1}" x2="{x}" y2="{y2-8}" stroke="{BLUE}" stroke-width="3"/>')
    P.append(f'<polygon points="{x-6},{y2-10} {x+6},{y2-10} {x},{y2}" fill="{BLUE}"/>')
    D.append(f'<mxCell id="a{len(D)}" style="endArrow=block;html=1;strokeColor={BLUE};strokeWidth=3;endFill=1;endSize=6;" edge="1" parent="1">'
             f'<mxGeometry relative="1" as="geometry"><mxPoint x="{x}" y="{y1}" as="sourcePoint"/><mxPoint x="{x}" y="{y2}" as="targetPoint"/></mxGeometry></mxCell>')


def arrow_h(x1, x2, y):
    P.append(f'<line x1="{x1}" y1="{y}" x2="{x2-8}" y2="{y}" stroke="{BLUE}" stroke-width="3"/>')
    P.append(f'<polygon points="{x2-10},{y-6} {x2-10},{y+6} {x2},{y}" fill="{BLUE}"/>')
    D.append(f'<mxCell id="a{len(D)}" style="endArrow=block;html=1;strokeColor={BLUE};strokeWidth=3;endFill=1;endSize=6;" edge="1" parent="1">'
             f'<mxGeometry relative="1" as="geometry"><mxPoint x="{x1}" y="{y}" as="sourcePoint"/><mxPoint x="{x2}" y="{y}" as="targetPoint"/></mxGeometry></mxCell>')
# ---------- 标题 ----------
rect(48, 30, 6, 40, BLUE, BLUE, 0)
text(68, 62, "OpenMIND 运行架构", 40, DARK, True)

# ---------- 左侧主链 ----------
panel(48, 110, 980, 120, "客户端 · Vue 3")
client = ["会议", "记录", "问答", "纪要", "任务", "工作区"]
for i, name in enumerate(client):
    chip(72 + i * 158, 168, 142, 54, name, True)

panel(48, 270, 980, 120, "接入层 · 103 端点")
access = ["JWT", "限流", "SSE", "统一错误"]
for i, name in enumerate(access):
    chip(72 + i * 238, 328, 218, 54, name, False)

panel(48, 430, 980, 120, "Agent 编排")
agent = ["意图路由", "工作流", "确认门", "会话"]
for i, name in enumerate(agent):
    chip(72 + i * 238, 488, 218, 54, name, True)

panel(48, 590, 980, 120, "业务服务 · 23 services")
biz = ["会议材料", "检索问答", "纪要行动", "任务问题", "知识库", "音频"]
for i, name in enumerate(biz):
    chip(72 + i * 158, 648, 142, 54, name, i < 3)

panel(48, 750, 980, 120, "数据层 · 23 表 / 33 迁移")
data = ["PostgreSQL", "pgvector", "文件", "Worker"]
for i, name in enumerate(data):
    chip(72 + i * 238, 808, 218, 54, name, i < 2)

# 主链依赖箭头
arrow_v(82, 234, 266)
arrow_v(82, 394, 426)
arrow_v(82, 554, 586)
arrow_v(82, 714, 746)

# ---------- 右侧 AI 与检索 ----------
panel(1060, 110, 492, 760, "AI 与检索")
for i, (name, solid) in enumerate((("LLM", True), ("Embedding", False), ("ASR", False))):
    chip(1076 + i * 160, 170, 140, 48, name, solid)
P.append(f'<line x1="1076" y1="242" x2="1536" y2="242" stroke="{LIGHT}" stroke-width="2"/>')

steps = [
    ("SQL 权限过滤", "user_id 隔离"),
    ("HNSW 召回", "m=16 · ef_c=64 · ef_s=40 · ≤200"),
    ("top_k = 5", "min_score=0.3 · 过采样 4×"),
    ("Judge 0.6", "低分复核"),
    ("生成 / 拒答", "来源标注 · 无证据拒答"),
]
ys = [(258, 84), (358, 92), (466, 92), (574, 92), (682, 80)]
for (main, sub), (y, h) in zip(steps, ys):
    two_line(1080, y, 452, h, main, sub, WHITE, BLUE, DARK, MUTED, 24)

arrow_v(1306, 342, 356)
arrow_v(1306, 450, 464)
arrow_v(1306, 558, 572)
arrow_v(1306, 666, 680)
text(1080, 812, "SQLite 回退：应用层余弦", 15, MUTED)

# 业务服务 → 检索
# 不画横向箭头：RAG 链从上方开始，横向连接会误导为指向 Judge

# ---------- 代码事实与底部 ----------
text(48, 896, "代码事实  19 路由 · 103 端点 · 23 services · 19 repositories · 23 表 · 33 迁移", 16, MUTED)
text(1552, 896, "异步 Worker · SKIP LOCKED / 3 次   |   本地同步 · manifest / client_op_id / 409", 15, MUTED, False, "end")
rect(48, 912, 1504, 44, BLUE, BLUE, 0, "基础设施  PostgreSQL · pgvector · Docker · 本地存储", 24, WHITE, True)
rect(48, 962, 1504, 34, LIGHT, BLUE, 2, "MVP 闭环  会议 → 材料 → 检索 → 纪要 → 行动项 → 任务", 22, DARK, True)

# 底部色带在 draw.io 中补两份
for (x, y, w, h, fill, stroke, label, size, color) in (
    (48, 912, 1504, 44, BLUE, BLUE, "基础设施  PostgreSQL · pgvector · Docker · 本地存储", 24, WHITE),
    (48, 962, 1504, 34, LIGHT, BLUE, "MVP 闭环  会议 → 材料 → 检索 → 纪要 → 行动项 → 任务", 22, DARK),
):
    s = (f"rounded=0;whiteSpace=wrap;html=1;fillColor={fill};strokeColor={stroke};strokeWidth=2;"
         f"fontColor={color};fontSize={size};fontStyle=1;align=center;verticalAlign=middle;")
    D.append(f'<mxCell id="b{len(D)}" value="{e(label)}" style="{s}" vertex="1" parent="1">'
             f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')
# ---------- 输出 ----------
svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">\n'
       f'<rect x="0" y="0" width="{W}" height="{H}" fill="{WHITE}"/>\n'
       '<g font-family="Microsoft YaHei UI, Microsoft YaHei, Segoe UI, Arial, sans-serif">\n'
       + "\n".join(P) + "\n</g>\n</svg>\n")
SVG_PATH.write_text(svg, encoding="utf-8")

D.insert(0, f'<mxCell id="title" value="OpenMIND 运行架构" style="text;html=1;strokeColor=none;fillColor=none;align=left;verticalAlign=middle;fontSize=40;fontColor={DARK};fontStyle=1;" vertex="1" parent="1"><mxGeometry x="68" y="28" width="520" height="48" as="geometry"/></mxCell>')
D.insert(1, f'<mxCell id="bar" value="" style="rounded=0;whiteSpace=wrap;html=1;fillColor={BLUE};strokeColor={BLUE};" vertex="1" parent="1"><mxGeometry x="48" y="30" width="6" height="40" as="geometry"/></mxCell>')
D.append(f'<mxCell id="facts" value="代码事实  19 路由 · 103 端点 · 23 services · 19 repositories · 23 表 · 33 迁移" style="text;html=1;strokeColor=none;fillColor=none;align=left;verticalAlign=middle;fontSize=16;fontColor={MUTED};" vertex="1" parent="1"><mxGeometry x="48" y="884" width="980" height="24" as="geometry"/></mxCell>')
D.append(f'<mxCell id="facts2" value="{e("异步 Worker · SKIP LOCKED / 3 次   |   本地同步 · manifest / client_op_id / 409")}" style="text;html=1;strokeColor=none;fillColor=none;align=right;verticalAlign=middle;fontSize=15;fontColor={MUTED};" vertex="1" parent="1"><mxGeometry x="1000" y="884" width="552" height="24" as="geometry"/></mxCell>')

drawio = (f'<mxfile host="app.diagrams.net" modified="2026-11-16T00:00:00.000Z" agent="OpenMIND" '
          f'version="24.7.17" type="device">\n<diagram id="openmind-arch-v4" name="OpenMIND 运行架构">\n'
          f'<mxGraphModel dx="1600" dy="1010" grid="1" gridSize="10" guides="1" tooltips="1" connect="1" '
          f'arrows="1" fold="1" page="0" pageScale="1" pageWidth="{W}" pageHeight="{H}" math="0" shadow="0">\n'
          f'<root>\n<mxCell id="0"/>\n<mxCell id="1" parent="0"/>\n'
          f'<mxCell id="bg" value="" style="rounded=0;whiteSpace=wrap;html=1;fillColor={WHITE};strokeColor=none;" vertex="1" parent="1">'
          f'<mxGeometry x="0" y="0" width="{W}" height="{H}" as="geometry"/></mxCell>\n'
          + "\n".join(D) + '\n</root>\n</mxGraphModel>\n</diagram>\n</mxfile>\n')
DRAWIO_PATH.write_text(drawio, encoding="utf-8")
print("SVG", SVG_PATH)
print("DRAWIO", DRAWIO_PATH)


