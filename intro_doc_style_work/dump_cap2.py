import sys
from docx import Document
doc = Document(sys.argv[1])
kids = list(doc.element.body.iterchildren())
for i in (70, 71, 73):
    el = kids[i]
    print("==== body[%d] = %s" % (i, el.tag.split("}")[-1]))
    print(el.xml)