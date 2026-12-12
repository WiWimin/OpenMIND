import sys
from docx import Document
from docx.oxml.ns import qn

doc = Document(sys.argv[1])
body = doc.element.body
kids = list(body.iterchildren())
for i, el in enumerate(kids):
    local = el.tag.split('}')[-1]
    if local == 'tbl':
        prev = kids[i - 1]
        nxt = kids[i + 1]
        txt = ''.join(prev.itertext())[:40].strip()
        print('TBL at body[%d] | prev=%s "%s" | next=%s "%s"' % (
            i, prev.tag.split('}')[-1], txt, nxt.tag.split('}')[-1], ''.join(nxt.itertext())[:30].strip()))
for p in doc.paragraphs:
    if p.text.strip().startswith(('表 3-1', '工程基线', '3 AI', '4 关键技术')):
        print('PARA [%s] %s' % (p.style.name, p.text.strip()[:60]))
