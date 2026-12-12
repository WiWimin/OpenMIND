import json, re
p = r"D:\aaa用户\项目\Ai Web项目\OpenMIND\techdoc8_review_work\page45.json"
raw = open(p, encoding="utf-8-sig").read()
data = json.loads(raw)
content = data["data"]["document"]["content"]
for m in re.finditer(r"<img[^>]*>", content):
    print("IMG", m.group(0)[:500])
    print("CTX", content[max(0,m.start()-200):m.end()+200].replace("\n"," "))
print("--- caption positions ---")
for m in re.finditer(r"图 4-1", content):
    print(content[max(0,m.start()-400):m.end()+80].replace("\n"," "))
