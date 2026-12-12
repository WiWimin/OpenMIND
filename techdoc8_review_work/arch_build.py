# -*- coding: utf-8 -*-
"""生成 OpenMIND 分层架构图：同一份布局输出 SVG 与 draw.io。"""
from __future__ import annotations

import html
from pathlib import Path

W, H = 1280, 820
OUT = Path(r"D:\aaa用户\项目\Ai Web项目\OpenMIND\techdoc8_review_work")
SVG_PATH = OUT / "arch_diagram_v2.svg"
DRAWIO_PATH = OUT / "OpenMIND-架构图.drawio"

INK = "#0F172A"
MUTED = "#64748B"
SOFT = "#475569"
BORDER = "#E2E8F0"
BLUE = "#2563EB"
BLUE_FILL = "#E8F2FF"
TEAL = "#0F766E"
TEAL_FILL = "#E6F6F2"
AMBER = "#D97706"
AMBER_FILL = "#FFF4E0"
SLATE_FILL = "#EEF1F5"
SLATE = "#64748B"
BG = "#F5F7FA"

P: list[str] = []
D: list[str] = []


def esc(t: str) -> str:
    return html.escape(t, quote=True)


def st(x, y, t, size, color, bold=False, anchor="start"):
    w = "700" if bold else "400"
    P.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{w}" fill="{color}" '
             f'text-anchor="{anchor}">{esc(t)}</text>')


def sr(x, y, w, h, fill, stroke, rx=12, sw=1, shadow=False):
    f = ' filter="url(#soft)"' if shadow else ""
    P.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" '
             f'stroke="{stroke}" stroke-width="{sw}"{f}/>')


def sc(cx, cy, r, fill):
    P.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{fill}"/>')


def dt(x, y, w, h, t, size, color, bold=False):
    s = (f"text;html=1;strokeColor=none;fillColor=none;align=left;verticalAlign=top;"
         f"spacing=0;fontSize={size};fontColor={color};fontStyle={1 if bold else 0};")
    D.append(f'<mxCell id="t{len(D)}" value="{esc(t)}" style="{s}" vertex="1" parent="1">'
             f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')


def dr(x, y, w, h, fill, stroke, label, rx=12, shadow=False, fs=24):
    s = (f"rounded=1;whiteSpace=wrap;html=1;fillColor={fill};strokeColor={stroke};"
         f"strokeWidth=1;fontColor={INK};fontSize={fs};align=left;verticalAlign=middle;"
         f"spacingLeft=16;spacingRight=12;arcSize={rx};shadow={1 if shadow else 0};")
    D.append(f'<mxCell id="r{len(D)}" value="{label}" style="{s}" vertex="1" parent="1">'
             f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')


def two(title, sub, ts=24, ss=19, scol=MUTED):
    return (f'<b style="font-size:{ts}px">{esc(title)}</b><br>'
            f'<span style="font-size:{ss}px;color:{scol}">{esc(sub)}</span>')


def band(num, label, base, cy):
    sc(44, cy, 11, BLUE)
    st(44, cy + 4, num, 13, "#FFFFFF", True, "middle")
    st(64, base, label, 20, MUTED, True)
    dt(64, base - 20, 240, 28, label, 20, MUTED, True)
    s = ("ellipse;whiteSpace=wrap;html=1;fillColor=#2563EB;strokeColor=none;"
         "fontColor=#FFFFFF;fontSize=13;fontStyle=1;")
    D.append(f'<mxCell id="c{num}" value="{num}" style="{s}" vertex="1" parent="1">'
             f'<mxGeometry x="33" y="{cy - 11}" width="22" height="22" as="geometry"/></mxCell>')
# ---------- 标题 ----------
sr(0, 0, W, H, BG, BG, 0, 0)
st(32, 46, "OPENMIND  /  个人会议 AI 助理", 18, MUTED)
st(32, 90, "分层架构", 44, INK, True)
st(32, 120, "自然语言入口，确定性执行；AI 只产候选，确认后才落库。", 20, SOFT)
sr(1096, 42, 152, 34, "#FFFFFF", BORDER, 17)
st(1172, 64, "MVP · 已实现", 16, BLUE, True, "middle")
dt(32, 28, 800, 30, "OPENMIND  /  个人会议 AI 助理", 18, MUTED)
dt(32, 52, 600, 56, "分层架构", 44, INK, True)
dt(32, 100, 980, 28, "自然语言入口，确定性执行；AI 只产候选，确认后才落库。", 20, SOFT)
dr(1096, 42, 152, 34, "#FFFFFF", BORDER, "MVP · 已实现", 17, fs=16)

# ---------- 主链 ----------
P.append('<line x1="44" y1="152" x2="44" y2="696" stroke="#CBD5E1" stroke-width="2"/>')
D.append('<mxCell id="spine" value="" style="endArrow=none;html=1;strokeColor=#CBD5E1;strokeWidth=2;" edge="1" parent="1">'
         '<mxGeometry relative="1" as="geometry"><mxPoint x="44" y="152" as="sourcePoint"/>'
         '<mxPoint x="44" y="696" as="targetPoint"/></mxGeometry></mxCell>')

# ---------- 1 客户端 ----------
band("1", "客户端", 158, 152)
sr(64, 168, 856, 64, BLUE_FILL, "#93C5FD", shadow=True)
st(84, 194, "Web 前端 · Vue 3", 25, "#0B3B8C", True)
st(84, 219, "会议 · 记录 · 问答 · 纪要 · 行动项 · 任务 · 工作区", 19, "#1E40AF")
dr(64, 168, 856, 64, BLUE_FILL, "#93C5FD",
   two("Web 前端 · Vue 3", "会议 · 记录 · 问答 · 纪要 · 行动项 · 任务 · 工作区", 25, 19, "#1E40AF"),
   shadow=True, fs=25)

# ---------- 2 接入与编排 ----------
band("2", "接入与编排", 270, 264)
sr(64, 280, 328, 72, TEAL_FILL, "#5EEAD4", shadow=True)
st(84, 306, "FastAPI 接入层", 24, TEAL, True)
st(84, 332, "JWT · 限流 · 统一错误体 · SSE", 19, "#115E59")
dr(64, 280, 328, 72, TEAL_FILL, "#5EEAD4",
   two("FastAPI 接入层", "JWT · 限流 · 统一错误体 · SSE", 24, 19, "#115E59"), shadow=True)
sr(404, 280, 516, 72, AMBER_FILL, "#FCD34D", shadow=True)
st(424, 306, "Agent 编排层", 24, "#92400E", True)
st(424, 332, "四级意图路由 · 声明式工作流 · 确认门", 19, "#92400E")
dr(404, 280, 516, 72, AMBER_FILL, "#FCD34D",
   two("Agent 编排层", "四级意图路由 · 声明式工作流 · 确认门", 24, 19, "#92400E"), shadow=True)

# ---------- 3 业务服务 ----------
band("3", "业务服务", 390, 384)
cards = [
    ("会议与材料", "meetings · materials"),
    ("检索与问答", "ai_chat · rag"),
    ("纪要与行动", "minutes · action_items"),
    ("任务与问题", "tasks · issues"),
    ("知识库与记忆", "knowledge · memory"),
    ("音频与转写", "audio · asr"),
]
for i, (title, sub) in enumerate(cards):
    row, col = divmod(i, 3)
    x, y = 64 + col * 290, 400 + row * 82
    sr(x, y, 276, 70, "#FFFFFF", "#D7DEE8", 10)
    P.append(f'<rect x="{x}" y="{y}" width="4" height="70" rx="2" fill="{BLUE}"/>')
    st(x + 18, y + 27, title, 24, INK, True)
    st(x + 18, y + 51, sub, 18, MUTED)
    dr(x, y, 276, 70, "#FFFFFF", "#D7DEE8", two(title, sub, 24, 18), 10)
# ---------- 4 AI 能力 ----------
band("4", "AI 能力", 590, 584)
ai = [
    ("LLM 网关", "OpenAI 兼容 · BYOK"),
    ("Embedding", "1024 维 · 批量 16"),
    ("RAG 检索", "SQL 过滤 · HNSW"),
    ("ASR", "FunASR / 外部兼容"),
]
for i, (title, sub) in enumerate(ai):
    x = 64 + i * 217
    sr(x, 600, 205, 64, "#EAF6FB", "#7DD3FC", 10)
    st(x + 14, 625, title, 24, "#0E7490", True)
    st(x + 14, 649, sub, 18, "#155E75")
    dr(x, 600, 205, 64, "#EAF6FB", "#7DD3FC", two(title, sub, 24, 18, "#155E75"), 10)

# ---------- 5 数据与执行 ----------
band("5", "数据与执行", 702, 696)
data = [
    ("PostgreSQL", "pgvector · 23 表 · 审计"),
    ("文件与模板", "storage · 10 种内置模板"),
    ("异步执行", "worker · async_jobs"),
]
for i, (title, sub) in enumerate(data):
    x = 64 + i * 290
    sr(x, 712, 276, 72, SLATE_FILL, "#CBD5E1", 10)
    st(x + 16, 739, title, 24, "#334155", True)
    st(x + 16, 763, sub, 18, SLATE)
    dr(x, 712, 276, 72, SLATE_FILL, "#CBD5E1", two(title, sub, 24, 18, SLATE), 10)

# ---------- 右侧约束 ----------
sr(952, 136, 296, 648, "#FFFFFF", BORDER, 14, shadow=True)
P.append(f'<rect x="952" y="136" width="296" height="5" rx="2.5" fill="{BLUE}"/>')
st(976, 180, "设计取舍", 24, INK, True)
st(976, 206, "四条硬约束", 17, MUTED)
dr(952, 136, 296, 648, "#FFFFFF", BORDER, "", 14, shadow=True)
dt(976, 160, 240, 28, "设计取舍", 24, INK, True)
dt(976, 184, 240, 24, "四条硬约束", 17, MUTED)

items = [
    ("01", "权限先于检索", ["SQL 先按 user_id / scope", "过滤，再走 HNSW。"]),
    ("02", "AI 只产候选", ["纪要、行动项、问题确认", "后才落库。"]),
    ("03", "长任务不阻塞", ["解析、索引、转写交给", "独立 worker。"]),
    ("04", "密钥不出后端", ["BYOK 密文存储，前端", "只见掩码。"]),
]
for i, (num, head, body) in enumerate(items):
    top = 238 + i * 136
    if i < 3:
        P.append(f'<line x1="976" y1="{top + 108}" x2="1224" y2="{top + 108}" stroke="#F1F5F9" stroke-width="1"/>')
    st(976, top, num, 16, "#94A3B8", True)
    st(1004, top, head, 21, INK, True)
    for j, line in enumerate(body):
        st(976, top + 30 + j * 24, line, 19, SOFT)
    dt(976, top - 16, 26, 22, num, 16, "#94A3B8", True)
    dt(1004, top - 16, 220, 26, head, 21, INK, True)
    for j, line in enumerate(body):
        dt(976, top + 12 + j * 24, 248, 24, line, 19, SOFT)

# ---------- 图例已移除，避免声明图中不存在的连线 ----------

svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">\n'
       '<defs><filter id="soft" x="-20%" y="-20%" width="140%" height="150%">'
       '<feDropShadow dx="0" dy="5" stdDeviation="8" flood-color="#0F172A" flood-opacity="0.08"/>'
       '</filter></defs>\n<g font-family="Microsoft YaHei UI, Microsoft YaHei, Segoe UI, Arial, sans-serif">\n'
       + "\n".join(P) + "\n</g>\n</svg>\n")
SVG_PATH.write_text(svg, encoding="utf-8")

drawio = (f'<mxfile host="app.diagrams.net" modified="2026-11-16T00:00:00.000Z" agent="OpenMIND" '
          f'version="24.7.17" type="device">\n<diagram id="openmind-arch" name="OpenMIND 架构">\n'
          f'<mxGraphModel dx="1280" dy="820" grid="1" gridSize="10" guides="1" tooltips="1" '
          f'connect="1" arrows="1" fold="1" page="0" pageScale="1" pageWidth="{W}" pageHeight="{H}" '
          f'math="0" shadow="0">\n<root>\n<mxCell id="0"/>\n<mxCell id="1" parent="0"/>\n'
          f'<mxCell id="bg" value="" style="rounded=0;whiteSpace=wrap;html=1;fillColor={BG};strokeColor=none;" '
          f'vertex="1" parent="1"><mxGeometry x="0" y="0" width="{W}" height="{H}" as="geometry"/></mxCell>\n'
          + "\n".join(D) + '\n</root>\n</mxGraphModel>\n</diagram>\n</mxfile>\n')
DRAWIO_PATH.write_text(drawio, encoding="utf-8")
print("SVG", SVG_PATH)
print("DRAWIO", DRAWIO_PATH)


