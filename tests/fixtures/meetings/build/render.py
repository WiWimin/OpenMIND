# -*- coding: utf-8 -*-
"""OpenMIND 测试素材渲染器：把极简 DSL 渲染成 docx / xlsx / pptx / pdf / 扫描 pdf / md。

DSL 说明（body 字符串）：
    # 标题        -> 一级标题（pptx 中为新建一页）
    ## 小标题     -> 加粗小标题
    - 条目        -> 项目符号
    |a|b|c|       -> 表格行，连续行合成一张表，第一行为表头
    [分页]        -> 分页（docx / pdf 生效）
    其余非空行    -> 正文段落
"""

import os
import tempfile

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from pptx import Presentation
from pptx.dml.color import RGBColor as PRGBColor
from pptx.util import Emu, Pt as PPt, Inches

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (KeepTogether, PageBreak, Paragraph,
                                SimpleDocTemplate, Spacer, Table, TableStyle)

FONT_PATH = r"C:\Windows\Fonts\msyh.ttc"
FONT_BOLD_PATH = r"C:\Windows\Fonts\msyhbd.ttc"
_FONT_NAME = "MSYH"
_FONT_BOLD = "MSYH-Bold"
_registered = False


def _register_fonts():
    global _registered
    if _registered:
        return
    pdfmetrics.registerFont(TTFont(_FONT_NAME, FONT_PATH, subfontIndex=0))
    try:
        pdfmetrics.registerFont(TTFont(_FONT_BOLD, FONT_BOLD_PATH, subfontIndex=0))
    except Exception:
        pdfmetrics.registerFont(TTFont(_FONT_BOLD, FONT_PATH, subfontIndex=0))
    _registered = True


def parse(body):
    """DSL -> blocks"""
    blocks = []
    lines = body.split("\n")
    i = 0
    while i < len(lines):
        raw = lines[i]
        line = raw.strip()
        if not line:
            i += 1
            continue
        if line == "[分页]":
            blocks.append(("pb",))
            i += 1
            continue
        if line.startswith("## "):
            blocks.append(("h2", line[3:].strip()))
            i += 1
            continue
        if line.startswith("# "):
            blocks.append(("h1", line[2:].strip()))
            i += 1
            continue
        if line.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                rows.append(cells)
                i += 1
            blocks.append(("table", rows[0], rows[1:]))
            continue
        if line.startswith("- "):
            items = []
            while i < len(lines) and lines[i].strip().startswith("- "):
                items.append(lines[i].strip()[2:].strip())
                i += 1
            blocks.append(("ul", items))
            continue
        blocks.append(("p", line))
        i += 1
    return blocks


# --------------------------------------------------------------------------- docx
def _set_run_font(run, size=10.5, bold=False, color=None, font="宋体"):
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.name = font
    run._element.rPr.rFonts.set(qn("w:eastAsia"), font)
    if color:
        run.font.color.rgb = RGBColor(*color)


def _add_page_field(paragraph):
    run = paragraph.add_run()
    fld = OxmlElement("w:fldSimple")
    fld.set(qn("w:instr"), "PAGE")
    run._element.addnext(fld)


def write_docx(path, doc):
    blocks = parse(doc["body"])
    d = Document()
    sec = d.sections[0]
    sec.top_margin, sec.bottom_margin = Cm(2.4), Cm(2.2)
    sec.left_margin, sec.right_margin = Cm(2.6), Cm(2.6)

    normal = d.styles["Normal"]
    normal.font.name = "宋体"
    normal.font.size = Pt(10.5)
    normal.element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
    normal.paragraph_format.line_spacing = 1.45
    normal.paragraph_format.space_after = Pt(4)

    # 页眉页脚
    header = sec.header.paragraphs[0]
    header.text = "OpenMIND 测试素材 · 内容均为虚构，仅用于功能与效率验证"
    header.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    for r in header.runs:
        _set_run_font(r, 8, color=(0x8C, 0x8C, 0x8C))
    footer = sec.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = footer.add_run("第 ")
    _set_run_font(r, 8, color=(0x8C, 0x8C, 0x8C))
    _add_page_field(footer)
    r2 = footer.add_run(" 页")
    _set_run_font(r2, 8, color=(0x8C, 0x8C, 0x8C))

    # 标题
    t = d.add_paragraph()
    t.paragraph_format.space_before = Pt(6)
    t.paragraph_format.space_after = Pt(2)
    _set_run_font(t.add_run(doc["title"]), 19, bold=True, font="黑体")

    if doc.get("subtitle"):
        st = d.add_paragraph()
        _set_run_font(st.add_run(doc["subtitle"]), 10.5, color=(0x59, 0x59, 0x59))

    meta = doc.get("meta") or []
    if meta:
        tb = d.add_table(rows=0, cols=4)
        tb.style = "Table Grid"
        tb.alignment = WD_TABLE_ALIGNMENT.LEFT
        pairs = meta
        for k in range(0, len(pairs), 2):
            row = tb.add_row().cells
            chunk = pairs[k:k + 2]
            for idx, (key, val) in enumerate(chunk):
                c1, c2 = row[idx * 2], row[idx * 2 + 1]
                p1 = c1.paragraphs[0]
                _set_run_font(p1.add_run(key), 8.5, bold=True, font="黑体")
                c1.width = Cm(2.6)
                p2 = c2.paragraphs[0]
                _set_run_font(p2.add_run(str(val)), 8.5)
            if len(chunk) == 1:
                _set_run_font(row[2].paragraphs[0].add_run(""), 8.5)
                _set_run_font(row[3].paragraphs[0].add_run(""), 8.5)
        d.add_paragraph()

    for blk in blocks:
        kind = blk[0]
        if kind == "h1":
            p = d.add_paragraph()
            p.paragraph_format.space_before = Pt(12)
            p.paragraph_format.space_after = Pt(4)
            _set_run_font(p.add_run(blk[1]), 13.5, bold=True, font="黑体")
        elif kind == "h2":
            p = d.add_paragraph()
            p.paragraph_format.space_before = Pt(8)
            _set_run_font(p.add_run(blk[1]), 11, bold=True, font="黑体")
        elif kind == "p":
            p = d.add_paragraph()
            p.paragraph_format.first_line_indent = Pt(21)
            _set_run_font(p.add_run(blk[1]), 10.5)
        elif kind == "ul":
            for item in blk[1]:
                p = d.add_paragraph(style="List Bullet")
                p.paragraph_format.space_after = Pt(2)
                _set_run_font(p.add_run(item), 10.5)
        elif kind == "table":
            header, rows = blk[1], blk[2]
            tb = d.add_table(rows=1, cols=len(header))
            tb.style = "Table Grid"
            tb.alignment = WD_TABLE_ALIGNMENT.CENTER
            for j, h in enumerate(header):
                cell = tb.rows[0].cells[j]
                cell.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
                _set_run_font(cell.paragraphs[0].add_run(h), 8.5, bold=True, font="黑体")
                shd = OxmlElement("w:shd")
                shd.set(qn("w:fill"), "F2F2F2")
                cell._tc.get_or_add_tcPr().append(shd)
            for r_ in rows:
                cells = tb.add_row().cells
                for j, v in enumerate(r_[: len(header)]):
                    _set_run_font(cells[j].paragraphs[0].add_run(v), 8.5)
            d.add_paragraph().paragraph_format.space_after = Pt(2)
        elif kind == "pb":
            d.add_page_break()

    os.makedirs(os.path.dirname(path), exist_ok=True)
    d.save(path)


# --------------------------------------------------------------------------- xlsx
THIN = Side(style="thin", color="D0D0D0")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)


def write_xlsx(path, doc):
    wb = openpyxl.Workbook()
    wb.remove(wb.active)
    for sheet in doc["sheets"]:
        ws = wb.create_sheet(sheet["name"][:31])
        row_i = 1
        if sheet.get("title"):
            ws.cell(row=1, column=1, value=sheet["title"]).font = Font(
                name="微软雅黑", size=13, bold=True)
            ws.merge_cells(start_row=1, start_column=1,
                           end_row=1, end_column=max(len(sheet["header"]), 4))
            row_i = 3
        header = sheet["header"]
        for j, h in enumerate(header, start=1):
            c = ws.cell(row=row_i, column=j, value=h)
            c.font = Font(name="微软雅黑", size=9.5, bold=True)
            c.fill = PatternFill("solid", fgColor="E8EEF7")
            c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            c.border = BORDER
        for i, r in enumerate(sheet["rows"], start=row_i + 1):
            for j, v in enumerate(r, start=1):
                c = ws.cell(row=i, column=j, value=v)
                c.font = Font(name="微软雅黑", size=9)
                c.alignment = Alignment(vertical="center", wrap_text=True)
                c.border = BORDER
        for j, w in enumerate(sheet.get("widths") or [], start=1):
            ws.column_dimensions[get_column_letter(j)].width = w
        if not sheet.get("widths"):
            for j in range(1, len(header) + 1):
                ws.column_dimensions[get_column_letter(j)].width = 16
        ws.freeze_panes = ws.cell(row=row_i + 1, column=1)
        ws.row_dimensions[row_i].height = 26
        ws.sheet_view.showGridLines = True
    os.makedirs(os.path.dirname(path), exist_ok=True)
    wb.save(path)


# --------------------------------------------------------------------------- pptx
def write_pptx(path, doc):
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blocks = parse(doc["body"])
    blank = prs.slide_layouts[6]

    # 封面
    s = prs.slides.add_slide(blank)
    box = s.shapes.add_textbox(Inches(0.9), Inches(2.3), Inches(11.5), Inches(1.6))
    tf = box.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = doc["title"]
    r.font.size = PPt(34)
    r.font.bold = True
    r.font.name = "微软雅黑"
    sub = s.shapes.add_textbox(Inches(0.95), Inches(4.0), Inches(11), Inches(1.0))
    sp = sub.text_frame.paragraphs[0]
    r = sp.add_run()
    r.text = doc.get("subtitle") or "OpenMIND 测试素材 · 虚构内容"
    r.font.size = PPt(14)
    r.font.name = "微软雅黑"
    if doc.get("meta"):
        meta_lines = " ｜ ".join(f"{k}：{v}" for k, v in doc["meta"][:5])
        mb = s.shapes.add_textbox(Inches(0.95), Inches(5.0), Inches(11.4), Inches(0.8))
        mp = mb.text_frame.paragraphs[0]
        rr = mp.add_run()
        rr.text = meta_lines
        rr.font.size = PPt(11)
        rr.font.name = "微软雅黑"

    slide = None
    body_tf = None
    for blk in blocks:
        kind = blk[0]
        if kind == "h1":
            slide = prs.slides.add_slide(blank)
            tbox = slide.shapes.add_textbox(Inches(0.7), Inches(0.45),
                                            Inches(11.9), Inches(0.95))
            tp = tbox.text_frame.paragraphs[0]
            rr = tp.add_run()
            rr.text = blk[1]
            rr.font.size = PPt(24)
            rr.font.bold = True
            rr.font.name = "微软雅黑"
            line = slide.shapes.add_connector(1, Inches(0.7), Inches(1.32),
                                              Inches(12.6), Inches(1.32))
            line.line.width = PPt(1.2)
            body_tf = slide.shapes.add_textbox(Inches(0.75), Inches(1.55),
                                               Inches(11.8), Inches(5.3)).text_frame
            body_tf.word_wrap = True
            continue
        if slide is None:
            continue
        if kind in ("p",):
            para = body_tf.add_paragraph()
            para.space_after = PPt(6)
            rr = para.add_run()
            rr.text = blk[1]
            rr.font.size = PPt(15)
            rr.font.name = "微软雅黑"
        elif kind == "h2":
            para = body_tf.add_paragraph()
            rr = para.add_run()
            rr.text = blk[1]
            rr.font.size = PPt(17)
            rr.font.bold = True
            rr.font.name = "微软雅黑"
        elif kind == "ul":
            for item in blk[1]:
                para = body_tf.add_paragraph()
                para.level = 0
                rr = para.add_run()
                rr.text = "• " + item
                rr.font.size = PPt(14.5)
                rr.font.name = "微软雅黑"
        elif kind == "table":
            header, rows = blk[1], blk[2]
            nrow, ncol = len(rows) + 1, len(header)
            shape = slide.shapes.add_table(
                nrow, ncol, Inches(0.75), Inches(1.6 + 0.55 * 0),
                Inches(11.8), Inches(0.4 * nrow))
            table = shape.table
            for j, h in enumerate(header):
                cell = table.cell(0, j)
                cell.text = h
                for para in cell.text_frame.paragraphs:
                    for rr in para.runs:
                        rr.font.size = PPt(11)
                        rr.font.bold = True
                        rr.font.name = "微软雅黑"
            for i, row in enumerate(rows, start=1):
                for j, v in enumerate(row[:ncol]):
                    cell = table.cell(i, j)
                    cell.text = str(v)
                    for para in cell.text_frame.paragraphs:
                        for rr in para.runs:
                            rr.font.size = PPt(10)
                            rr.font.name = "微软雅黑"
            body_tf = slide.shapes.add_textbox(Inches(0.75), Inches(6.7),
                                               Inches(11.8), Inches(0.5)).text_frame

    # 页脚
    for idx, sl in enumerate(prs.slides, start=1):
        fb = sl.shapes.add_textbox(Inches(0.7), Inches(6.95), Inches(11.9), Inches(0.4))
        p = fb.text_frame.paragraphs[0]
        rr = p.add_run()
        rr.text = f"OpenMIND 测试素材 · 虚构数据 ｜ {idx}"
        rr.font.size = PPt(9)
        rr.font.name = "微软雅黑"
        rr.font.color.rgb = PRGBColor(0x59, 0x59, 0x59)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    prs.save(path)


# --------------------------------------------------------------------------- pdf
def _pdf_styles():
    _register_fonts()
    return {
        "title": ParagraphStyle("t", fontName=_FONT_BOLD, fontSize=18, leading=26,
                                spaceAfter=6),
        "sub": ParagraphStyle("s", fontName=_FONT_NAME, fontSize=9, leading=14,
                              textColor=colors.HexColor("#595959"), spaceAfter=8),
        "h1": ParagraphStyle("h1", fontName=_FONT_BOLD, fontSize=12.5, leading=19,
                             spaceBefore=10, spaceAfter=4),
        "h2": ParagraphStyle("h2", fontName=_FONT_BOLD, fontSize=10.5, leading=17,
                             spaceBefore=6, spaceAfter=2),
        "p": ParagraphStyle("p", fontName=_FONT_NAME, fontSize=9.5, leading=16,
                            firstLineIndent=19, spaceAfter=2, wordWrap="CJK"),
        "li": ParagraphStyle("li", fontName=_FONT_NAME, fontSize=9.5, leading=15.5,
                             leftIndent=12, bulletIndent=2, spaceAfter=1),
        "cell": ParagraphStyle("c", fontName=_FONT_NAME, fontSize=8, leading=11.5,
                               wordWrap="CJK"),
        "cellh": ParagraphStyle("ch", fontName=_FONT_BOLD, fontSize=8, leading=11.5,
                                alignment=TA_CENTER, wordWrap="CJK"),
    }


class _NumberedCanvas:
    pass


def write_pdf(path, doc, scanned=False, pages_hint=None, watermark=None):
    from reportlab.pdfgen import canvas as pdfcanvas

    st = _pdf_styles()
    blocks = parse(doc["body"])
    tmpdir = tempfile.mkdtemp()
    tmp_pdf = os.path.join(tmpdir, "src.pdf")

    def on_page(canv, docp):
        canv.saveState()
        canv.setFont(_FONT_NAME, 7.5)
        canv.setFillColor(colors.HexColor("#8C8C8C"))
        canv.drawString(2 * cm, A4[1] - 1.3 * cm,
                        "OpenMIND 测试素材 · 内容虚构，仅用于功能与效率验证")
        canv.drawRightString(A4[0] - 2 * cm, 1.2 * cm, f"第 {docp.page} 页")
        canv.setStrokeColor(colors.HexColor("#DDDDDD"))
        canv.line(2 * cm, A4[1] - 1.55 * cm, A4[0] - 2 * cm, A4[1] - 1.55 * cm)
        canv.restoreState()

    docp = SimpleDocTemplate(tmp_pdf, pagesize=A4,
                             leftMargin=2 * cm, rightMargin=2 * cm,
                             topMargin=1.9 * cm, bottomMargin=1.7 * cm,
                             title=doc["title"], author="OpenMIND test corpus")
    flow = [Paragraph(doc["title"], st["title"])]
    if doc.get("subtitle"):
        flow.append(Paragraph(doc["subtitle"], st["sub"]))
    meta = doc.get("meta") or []
    if meta:
        rows = [[Paragraph(k, st["cellh"]), Paragraph(str(v), st["cell"]),
                 Paragraph(k2, st["cellh"]), Paragraph(str(v2), st["cell"])]
                for (k, v), (k2, v2) in zip(meta[0::2],
                                            (meta[1::2] + [("", "")] * len(meta))[: len(meta[0::2])])]
        t = Table(rows, colWidths=[3.0 * cm, 5.6 * cm, 3.0 * cm, 5.6 * cm])
        t.setStyle(TableStyle([
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CCCCCC")),
            ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#F5F7FA")),
            ("BACKGROUND", (2, 0), (2, -1), colors.HexColor("#F5F7FA")),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ]))
        flow += [Spacer(1, 6), t, Spacer(1, 10)]

    for blk in blocks:
        kind = blk[0]
        if kind == "h1":
            flow.append(Paragraph(blk[1], st["h1"]))
        elif kind == "h2":
            flow.append(Paragraph(blk[1], st["h2"]))
        elif kind == "p":
            flow.append(Paragraph(blk[1], st["p"]))
        elif kind == "ul":
            for item in blk[1]:
                flow.append(Paragraph(item, st["li"], bulletText="•"))
        elif kind == "table":
            header, rows = blk[1], blk[2]
            data = [[Paragraph(h, st["cellh"]) for h in header]]
            for r in rows:
                data.append([Paragraph(str(v), st["cell"]) for v in r[: len(header)]])
            total_w = A4[0] - 4 * cm
            ncol = len(header)
            weights = [max(len(h) + 4, 8) for h in header]
            s = sum(weights)
            cw = [total_w * w / s for w in weights]
            t = Table(data, colWidths=cw, repeatRows=1)
            t.setStyle(TableStyle([
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CCCCCC")),
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#EDF1F7")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ]))
            flow += [t, Spacer(1, 8)]
        elif kind == "pb":
            flow.append(PageBreak())

    docp.build(flow, onFirstPage=on_page, onLaterPages=on_page)

    os.makedirs(os.path.dirname(path), exist_ok=True)
    if not scanned:
        os.replace(tmp_pdf, path)
        return

    import pymupdf
    from PIL import Image, ImageEnhance, ImageFilter
    import random

    src = pymupdf.open(tmp_pdf)
    images = []
    rnd = random.Random(20270114)
    for page in src:
        pix = page.get_pixmap(dpi=150)
        img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
        # 轻微灰底 + 对比度下降 + 高斯模糊，模拟复印/扫描质感
        img = ImageEnhance.Brightness(img).enhance(0.96)
        img = ImageEnhance.Contrast(img).enhance(0.78)
        img = img.filter(ImageFilter.GaussianBlur(0.6))
        img = img.rotate(0.45, fillcolor=(250, 249, 246), resample=Image.BICUBIC)
        # 叠加纸纹噪声
        noise = Image.effect_noise((img.width, img.height), 22).convert("L")
        img = Image.blend(img, Image.merge("RGB", (noise, noise, noise)), 0.05)
        images.append(img)
    src.close()
    images[0].save(path, "PDF", resolution=150.0, save_all=True,
                   append_images=images[1:])


def write_wireframe_pdf(path, doc):
    """线框图：用 reportlab 画低保真界面，再整体栅格化成图片型 PDF（测 OCR）。"""
    from reportlab.pdfgen import canvas as pdfcanvas
    _register_fonts()
    W, H = A4[0], A4[1]
    tmpdir = tempfile.mkdtemp()
    tmp_pdf = os.path.join(tmpdir, "wf.pdf")
    c = pdfcanvas.Canvas(tmp_pdf, pagesize=A4)
    screens = doc["screens"]
    for idx, sc in enumerate(screens, start=1):
        c.setFont(_FONT_BOLD, 13)
        c.drawString(2 * cm, H - 2.2 * cm, sc["title"])
        c.setFont(_FONT_NAME, 8.5)
        c.setFillColor(colors.HexColor("#666666"))
        c.drawString(2 * cm, H - 2.75 * cm, f"页面 {idx}/{len(screens)} · {sc.get('note','')}")
        c.setFillColor(colors.black)

        # 设备外框
        x0, y0, w, h = 3.2 * cm, 3.0 * cm, 14.6 * cm, 20.0 * cm
        c.roundRect(x0, y0, w, h, 0.6 * cm, stroke=1, fill=0)
        y = y0 + h - 1.2 * cm
        c.setFont(_FONT_NAME, 7.5)
        c.drawString(x0 + 0.5 * cm, y + 0.55 * cm, "OpenMIND / 会议工作台（低保真）")
        c.line(x0, y + 0.35 * cm, x0 + w, y + 0.35 * cm)

        y -= 0.9 * cm
        for blk in sc["blocks"]:
            kind = blk[0]
            if kind == "bar":
                c.rect(x0 + 0.7 * cm, y - 0.55 * cm, w - 1.4 * cm, 0.55 * cm, stroke=1, fill=0)
                c.setFont(_FONT_NAME, 8)
                c.drawString(x0 + 0.9 * cm, y - 0.38 * cm, blk[1])
                y -= 0.95 * cm
            elif kind == "box":
                bh = blk[2] * cm
                c.rect(x0 + 0.7 * cm, y - bh, w - 1.4 * cm, bh, stroke=1, fill=0)
                c.setFont(_FONT_NAME, 8)
                c.drawString(x0 + 0.9 * cm, y - 0.38 * cm, blk[1])
                for i, txt in enumerate(blk[3]):
                    c.setFont(_FONT_NAME, 7)
                    c.setFillColor(colors.HexColor("#444444"))
                    c.drawString(x0 + 1.1 * cm, y - 0.72 * cm - i * 0.45 * cm, "· " + txt)
                    c.setFillColor(colors.black)
                y -= bh + 0.35 * cm
            elif kind == "split":
                left, right, txt_l, txt_r = blk[1], blk[2], blk[3], blk[4]
                c.rect(x0 + 0.7 * cm, y - 4.2 * cm, (w - 1.6 * cm) * left, 4.2 * cm, stroke=1, fill=0)
                c.rect(x0 + 0.7 * cm + (w - 1.6 * cm) * left, y - 4.2 * cm,
                       (w - 1.6 * cm) * (1 - left), 4.2 * cm, stroke=1, fill=0)
                c.setFont(_FONT_NAME, 8)
                c.drawString(x0 + 0.95 * cm, y - 0.4 * cm, txt_l)
                c.drawString(x0 + 0.95 * cm + (w - 1.6 * cm) * left, y - 0.4 * cm, txt_r)
                y -= 4.5 * cm
            elif kind == "note":
                c.setFont(_FONT_NAME, 7)
                c.setFillColor(colors.HexColor("#8C8C8C"))
                c.drawString(x0 + 0.7 * cm, y - 0.3 * cm, "批注：" + blk[1])
                c.setFillColor(colors.black)
                y -= 0.7 * cm
        c.setFont(_FONT_NAME, 7)
        c.showPage()
    c.save()

    import pymupdf
    from PIL import Image
    src = pymupdf.open(tmp_pdf)
    imgs = []
    for page in src:
        pix = page.get_pixmap(dpi=140)
        imgs.append(Image.frombytes("RGB", (pix.width, pix.height), pix.samples))
    src.close()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    imgs[0].save(path, "PDF", resolution=140.0, save_all=True, append_images=imgs[1:])


# --------------------------------------------------------------------------- md
def write_md(path, doc):
    lines = [f"# {doc['title']}", ""]
    if doc.get("subtitle"):
        lines += [f"> {doc['subtitle']}", ""]
    meta = doc.get("meta") or []
    if meta:
        lines.append("| 项 | 内容 |")
        lines.append("| --- | --- |")
        for k, v in meta:
            lines.append(f"| {k} | {v} |")
        lines.append("")
    for blk in parse(doc["body"]):
        kind = blk[0]
        if kind == "h1":
            lines += [f"## {blk[1]}", ""]
        elif kind == "h2":
            lines += [f"### {blk[1]}", ""]
        elif kind == "p":
            lines += [blk[1], ""]
        elif kind == "ul":
            lines += [f"- {x}" for x in blk[1]] + [""]
        elif kind == "table":
            lines.append("| " + " | ".join(blk[1]) + " |")
            lines.append("| " + " | ".join(["---"] * len(blk[1])) + " |")
            for r in blk[2]:
                lines.append("| " + " | ".join(r) + " |")
            lines.append("")
        elif kind == "pb":
            lines += ["---", ""]
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines).rstrip() + "\n")


