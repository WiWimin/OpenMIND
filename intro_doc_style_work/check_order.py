import sys
from docx import Document
from docx.oxml.ns import qn

ORDER = {
    'tblPr': ['tblStyle', 'tblpPr', 'tblOverlap', 'bidiVisual', 'tblStyleRowBandSize', 'tblStyleColBandSize',
              'tblW', 'jc', 'tblCellSpacing', 'tblInd', 'tblBorders', 'shd', 'tblLayout', 'tblCellMar',
              'tblLook', 'tblCaption', 'tblDescription'],
    'trPr': ['cnfStyle', 'divId', 'gridBefore', 'gridAfter', 'wBefore', 'wAfter', 'cantSplit', 'trHeight',
             'tblHeader', 'tblCellSpacing', 'jc', 'hidden'],
    'tcPr': ['cnfStyle', 'tcW', 'gridSpan', 'hMerge', 'vMerge', 'tcBorders', 'shd', 'noWrap', 'tcMar',
             'textDirection', 'tcFitText', 'vAlign', 'hideVertMerge'],
    'pPr': ['pStyle', 'keepNext', 'keepLines', 'pageBreakBefore', 'framePr', 'widowControl', 'numPr',
            'suppressLineNumbers', 'pBdr', 'shd', 'tabs', 'suppressAutoHyphens', 'kinsoku', 'wordWrap',
            'overflowPunct', 'topLinePunct', 'autoSpaceDE', 'autoSpaceDN', 'bidi', 'adjustRightInd',
            'snapToGrid', 'spacing', 'ind', 'contextualSpacing', 'mirrorIndents', 'suppressOverlap', 'jc',
            'textDirection', 'textAlignment', 'textboxTightWrap', 'outlineLvl', 'divId', 'cnfStyle', 'rPr',
            'sectPr', 'pPrChange'],
    'rPr': ['rStyle', 'rFonts', 'b', 'bCs', 'i', 'iCs', 'caps', 'smallCaps', 'strike', 'dstrike', 'outline',
            'shadow', 'emboss', 'imprint', 'noProof', 'snapToGrid', 'vanish', 'webHidden', 'color',
            'spacing', 'w', 'kern', 'position', 'sz', 'szCs', 'highlight', 'u', 'effect', 'bdr', 'shd',
            'fitText', 'vertAlign', 'rtl', 'cs', 'em', 'lang', 'eastAsianLayout', 'specVanish', 'oMath'],
}

W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'


def check(el, label, problems):
    local = el.tag.split('}')[-1]
    if local not in ORDER:
        return
    seq = ORDER[local]
    names = [c.tag.split('}')[-1] for c in el]
    idx = [-1 if n not in seq else seq.index(n) for n in names]
    if any(i < 0 for i in idx):
        problems.append('%s <%s> unexpected child %s' % (label, local, names))
    if idx != sorted(idx):
        problems.append('%s <%s> order %s' % (label, local, names))


doc = Document(sys.argv[1])
problems = []
for ti, t in enumerate(doc.tables):
    check(t._tbl.tblPr, 'T%d tblPr' % (ti + 1), problems)
    for ri, row in enumerate(t.rows):
        check(row._tr.find(qn('w:trPr')), 'T%d R%d trPr' % (ti + 1, ri + 1), problems)
        for ci, cell in enumerate(row.cells):
            tcpr = cell._tc.find(qn('w:tcPr'))
            check(tcpr, 'T%d R%d C%d tcPr' % (ti + 1, ri + 1, ci + 1), problems)
            for p in cell.paragraphs:
                check(p._p.find(qn('w:pPr')), 'cell para pPr', problems)
                for r in p.runs:
                    check(r._r.find(qn('w:rPr')), 'cell run rPr', problems)
print('tables:', len(doc.tables))
for t in doc.tables:
    print('rows=%d cols=%d' % (len(t.rows), len(t.columns)))
    print('  header:', [c.text for c in t.rows[0].cells])
    print('  last:', [c.text for c in t.rows[-1].cells])
print('problems:', len(problems))
for p in problems[:20]:
    print(' -', p)
