import sys
from docx import Document
doc = Document(sys.argv[1])
kids = list(doc.element.body.iterchildren())
print(kids[72].xml)
print("=====NEXT=====")
print(kids[74].xml)