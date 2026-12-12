# -*- coding: utf-8 -*-
from docx import Document
p = r"D:\aaa用户\项目\Ai Web项目\OpenMIND\OpenMIND-技术文档-8.4.docx"
d = Document(p)
keys = ["已实现范围覆盖","围绕上述定位","（1）后端环境","（3）数据与 AI 环境","（4）容器与端口","（1）技术可行性","年轮的业务闭环","约束：MVP","系统为前后端分离","如图 4-1 所示","该图自上而下展示前端","后端按业务领域划分","系统共 16 张","该表列出 16 张","（3）向量列与检索索引","为便于评审复现","年轮最具架构代表性","两条检索泳道","如图 4-2 所示","该图展示用户问题","这一数据流的关键收益","年轮对关键实体","会议管理提供创建","会前准备由材料","纪要按照模板生成","本地工作区使用","工作区定位为","LLMClient 统一封装","Embedding 维度固定","Prompt 集中于","代码基线为","（1）容器单元/接口测试","（2）隔离测试栈","E2E 共 8 个","（1）双来源权限下推","（5）协议抽象","（6）本地工作区","截至当前版本","五个关键词","（1）API Router","（2）HTTP 路由装饰器","（3）ORM 表","（4）测试统计","API 共 16 个","该表列出 16 个路由","六个能力点","第六章 AI 技术方案","5.7 模型配置","模型配置支持 LLM BYOK","（6）模型探测"]
for k in keys:
    hits=[x for x in d.paragraphs if x.text.strip().startswith(k)]
    print(f"{len(hits)} | {k} | {[x.text[:60] for x in hits]}")
print("TABLES")
for i,t in enumerate(d.tables):
    print(i,[c.text.strip() for c in t.rows[0].cells])
    for r in t.rows[1:]:
        print("   ",[c.text.strip()[:20] for c in r.cells])
