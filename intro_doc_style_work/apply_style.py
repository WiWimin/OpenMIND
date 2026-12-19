import copy
import sys
from docx import Document
from docx.shared import Pt
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

HDR_FILL = 'EAEEF2'
LBL_FILL = 'F4F6F8'
LINE_STRONG = 'A6B1BD'
LINE_SOFT = 'D3D9DF'
TEXT_W = 9072
FONT_PT = 10.5


def mk(tag, attrs=None):
    name = tag[2:] if tag.startswith('w:') else tag
    e = OxmlElement('w:%s' % name)
    if attrs:
        for k, v in attrs.items():
            e.set(qn('w:%s' % k), str(v))
    return e


def sub(parent, tag, attrs=None):
    c = mk(tag, attrs)
    parent.append(c)
    return c


def build_tblpr(old, total_w):
    new = mk('tblPr')
    st = old.find(qn('w:tblStyle')) if old is not None else None
    new.append(st if st is not None else mk('tblStyle', {'val': '37'}))
    sub(new, 'tblW', {'w': total_w, 'type': 'dxa'})
    sub(new, 'jc', {'val': 'center'})
    sub(new, 'tblInd', {'w': '0', 'type': 'dxa'})
    b = sub(new, 'tblBorders')
    sub(b, 'top', {'val': 'single', 'sz': 8, 'space': '0', 'color': LINE_STRONG})
    sub(b, 'left', {'val': 'nil', 'sz': 0, 'space': '0', 'color': 'auto'})
    sub(b, 'bottom', {'val': 'single', 'sz': 8, 'space': '0', 'color': LINE_STRONG})
    sub(b, 'right', {'val': 'nil', 'sz': 0, 'space': '0', 'color': 'auto'})
    sub(b, 'insideH', {'val': 'single', 'sz': 4, 'space': '0', 'color': LINE_SOFT})
    sub(b, 'insideV', {'val': 'single', 'sz': 4, 'space': '0', 'color': LINE_SOFT})
    sub(new, 'tblLayout', {'type': 'fixed'})
    m = sub(new, 'tblCellMar')
    sub(m, 'top', {'w': 100, 'type': 'dxa'})
    sub(m, 'left', {'w': 170, 'type': 'dxa'})
    sub(m, 'bottom', {'w': 100, 'type': 'dxa'})
    sub(m, 'right', {'w': 170, 'type': 'dxa'})
    sub(new, 'tblLook', {'val': '04A0', 'firstRow': 1, 'lastRow': 0, 'firstColumn': 0,
                         'lastColumn': 0, 'noHBand': 0, 'noVBand': 1})
    return new


def set_row(row, height, header=False):
    tr = row._tr
    old = tr.find(qn('w:trPr'))
    if old is not None:
        tr.remove(old)
    trpr = mk('w:trPr')
    sub(trpr, 'cantSplit')
    sub(trpr, 'trHeight', {'val': height, 'hRule': 'atLeast'})
    if header:
        sub(trpr, 'tblHeader')
    tr.insert(0, trpr)


def set_para(p, jc):
    old = p.find(qn('w:pPr'))
    rpr = old.find(qn('w:rPr')) if old is not None else None
    pst = old.find(qn('w:pStyle')) if old is not None else None
    new = mk('w:pPr')
    if pst is not None:
        new.append(copy.deepcopy(pst))
    sub(new, 'spacing', {'before': '0', 'after': '0', 'line': '280', 'lineRule': 'auto'})
    sub(new, 'ind', {'firstLine': '0', 'left': '0', 'right': '0'})
    sub(new, 'jc', {'val': jc})
    if rpr is not None:
        new.append(copy.deepcopy(rpr))
    if old is not None:
        p.remove(old)
    p.insert(0, new)


def style_run(run, bold):
    f = run.font
    f.bold = bold
    f.size = Pt(FONT_PT)
    f.name = 'Times New Roman'
    rpr = run._r.get_or_add_rPr()
    rf = rpr.find(qn('w:rFonts'))
    if rf is None:
        rf = mk('rFonts')
        rpr.insert(0, rf)
    rf.set(qn('w:eastAsia'), '宋体')
    rf.set(qn('w:hint'), 'eastAsia')


def style_cell(cell, width, header, label):
    tc = cell._tc
    old = tc.find(qn('w:tcPr'))
    new = mk('w:tcPr')
    sub(new, 'tcW', {'w': width, 'type': 'dxa'})
    if header:
        bd = sub(new, 'tcBorders')
        sub(bd, 'bottom', {'val': 'single', 'sz': 8, 'space': '0', 'color': LINE_STRONG})
    fill = HDR_FILL if header else (LBL_FILL if label else None)
    if fill:
        sub(new, 'shd', {'val': 'clear', 'color': 'auto', 'fill': fill})
    sub(new, 'vAlign', {'val': 'center'})
    if old is not None:
        tc.remove(old)
    tc.insert(0, new)
    jc = 'center' if (header or label) else 'left'
    for p in cell.paragraphs:
        set_para(p._p, jc)
        for r in p.runs:
            style_run(r, header or label)


def restyle(table, widths, header_rows=1, label_col=True):
    tbl = table._tbl
    old = tbl.tblPr
    new = build_tblpr(old, sum(widths))
    if old is not None:
        tbl.remove(old)
    tbl.insert(0, new)
    grid = tbl.find(qn('w:tblGrid'))
    if grid is not None:
        cols = grid.findall(qn('w:gridCol'))
        for i, c in enumerate(cols):
            if i < len(widths):
                c.set(qn('w:w'), str(widths[i]))
    for ri, row in enumerate(table.rows):
        set_row(row, 620 if ri < header_rows else 540, header=ri < header_rows)
        for ci, cell in enumerate(row.cells):
            style_cell(cell, widths[ci], ri < header_rows, label_col and ci == 0)


def find_para(doc, prefix):
    for p in doc.paragraphs:
        if p.text.strip().startswith(prefix):
            return p
    raise SystemExit('anchor not found: %s' % prefix)


def make_caption(doc, text, base_prefix):
    base = find_para(doc, base_prefix)
    p = copy.deepcopy(base._p)
    for tag in ('w14:paraId', 'w14:textId'):
        key = '{http://schemas.microsoft.com/office/word/2010/wordml}' + tag.split(':')[1]
        if p.get(key) is not None:
            del p.attrib[key]
    ppr = p.find(qn('w:pPr'))
    if ppr is None:
        ppr = mk('pPr')
        p.insert(0, ppr)
    for tag in ('w:spacing', 'w:keepNext'):
        for el in ppr.findall(qn(tag)):
            ppr.remove(el)
    pst = ppr.find(qn('w:pStyle'))
    idx = 1 if pst is not None else 0
    ppr.insert(idx, mk('keepNext'))
    spac = mk('spacing', {'before': '240', 'after': '80', 'line': '276', 'lineRule': 'auto'})
    ppr.insert(idx + 1, spac)
    runs = p.findall(qn('w:r'))
    for extra in runs[1:]:
        p.remove(extra)
    for t in runs[0].findall(qn('w:t')):
        runs[0].remove(t)
    t = mk('t')
    t.text = text
    t.set('{http://www.w3.org/XML/1998/namespace}space', 'preserve')
    runs[0].append(t)
    return p


def main():
    target = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else target
    doc = Document(target)

    # 1. 2.7 对比表：按原列比例换算为固定 dxa 宽度
    t1 = doc.tables[0]
    restyle(t1, [1960, 1468, 1982, 3661])

    # 2. 第 3 节新增表格
    data = [
        ('测试层级', '验证手段与覆盖范围', '关键结果'),
        ('响应模拟（Mock）', '以 Mock 固化模型响应，覆盖限流、鉴权失败、额度不足、非法 JSON、向量维度异常等异常语义', '22 项状态码与错误码断言通过'),
        ('检索效果评测', '固定评测集：18 篇语料、36 条正样本、16 条负样本', 'hit@5 = 0.972，MRR = 0.944，负样本拦截率 1.000，指标全部达标'),
        ('端到端闭环验证', '真实模型、数据库与浏览器联动，覆盖注册到行动项转任务全链路，并增加后端关键数据二次断言', '8 个核心用例连续 3 轮通过'),
        ('工程基线回归', 'ruff 规范校验、后端 pytest、前端用例、PostgreSQL 集成测试与重启持久性验证', '后端 745 用例全量通过，前端 508 个用例，数据库 13 项集成测试'),
        ('暂未覆盖项', '云端 ASR、并发压测、跨浏览器兼容、本地目录真实读写', '标记为阻塞或未执行，不计入通过统计'),
    ]
    anchor = find_para(doc, '工程基线包含')
    cap = make_caption(doc, '表 3-1 AI 应用测试分层与验证结果', '图 4-1')
    anchor._p.addnext(cap)

    table = doc.add_table(rows=len(data), cols=3, style='Table Grid')
    for ri, row in enumerate(data):
        for ci, text in enumerate(row):
            cell = table.cell(ri, ci)
            cell.paragraphs[0].add_run(text)
    cap.addnext(table._tbl)
    restyle(table, [1760, 3860, 3452])

    doc.save(out)
    print('done -> %s' % out)


main()
