import json
from docx import Document

path = r"D:\aaa用户\项目\Ai Web项目\OpenMIND\techdoc8_review_work\SOURCE_DOCX.docx"
doc = Document(path)

paras = []
for i, p in enumerate(doc.paragraphs):
    paras.append({"i": i, "style": p.style.name, "text": p.text, "runs": len(p.runs)})

tables = []
for ti, t in enumerate(doc.tables):
    rows = []
    for ri, row in enumerate(t.rows):
        cells = [c.text for c in row.cells]
        rows.append(cells)
    tables.append({"t": ti, "rows": rows})

with open(r"D:\aaa用户\项目\Ai Web项目\OpenMIND\techdoc8_review_work\structure.json", "w", encoding="utf-8") as f:
    json.dump({"paragraphs": paras, "tables": tables}, f, ensure_ascii=False, indent=1)

for p in paras:
    print(f"{p['i']:04d} | {p['style']} | {p['text'][:90]}")
