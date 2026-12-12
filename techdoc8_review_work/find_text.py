# -*- coding: utf-8 -*-
from docx import Document
d = Document(r"D:\aaa用户\项目\Ai Web项目\OpenMIND\OpenMIND-技术文档-8.4.docx")
for i, p in enumerate(d.paragraphs):
    t = p.text.strip()
    if ("关键词" in t) or ("能力点" in t):
        print(i, repr(t))
