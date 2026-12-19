import sys
from docx import Document

path = sys.argv[1]
doc = Document(path)
t = doc.tables[0]
print("TBLPR:", t._tbl.tblPr.xml)
for cell in t.rows[0].cells:
    print("--- cell p xml")
    print(cell.paragraphs[0]._p.xml)
