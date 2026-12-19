# -*- coding: utf-8 -*-
"""就地修订 OpenMIND 技术文档：按代码实际更新统计、机制与图示。"""
from __future__ import annotations

import copy
import sys
from pathlib import Path

from docx import Document
from docx.oxml.ns import qn
from docx.shared import Emu
from docx.text.paragraph import Paragraph

WORK = Path(r"D:\aaa用户\项目\Ai Web项目\OpenMIND\techdoc8_review_work")
TARGET = Path(r"D:\aaa用户\项目\Ai Web项目\OpenMIND\OpenMIND-技术文档-8.4.docx")
ARCH_PNG = WORK / "new_arch.png"
RAG_PNG = WORK / "new_rag.png"
DEPLOY_PNG = WORK / "new_deploy.png"


def set_para_text(p: Paragraph, text: str) -> None:
    if p.runs:
        p.runs[0].text = text
        for r in p.runs[1:]:
            r._element.getparent().remove(r._element)
    else:
        p.add_run(text)


def replace_para(doc: Document, anchor: str, new_text: str) -> None:
    matches = [p for p in doc.paragraphs if p.text.strip().startswith(anchor)]
    if len(matches) != 1:
        raise RuntimeError(f"锚点命中 {len(matches)} 处：{anchor}")
    set_para_text(matches[0], new_text)


def table_with(doc: Document, *labels: str):
    for t in doc.tables:
        head = [c.text.strip() for c in t.rows[0].cells]
        if all(any(lbl in h for h in head) for lbl in labels):
            return t
    raise RuntimeError(f"未找到表：{labels}")


def row_with(table, label: str):
    for r in table.rows:
        if r.cells[0].text.strip() == label:
            return r
    raise RuntimeError(f"未找到行：{label}")


def set_cell(cell, text: str) -> None:
    for extra in cell.paragraphs[1:]:
        extra._element.getparent().remove(extra._element)
    set_para_text(cell.paragraphs[0], text)


def set_row(row, values: list[str]) -> None:
    for cell, value in zip(row.cells, values):
        set_cell(cell, value)


def append_row(table):
    tr = table.rows[-1]._tr
    new_tr = copy.deepcopy(tr)
    tr.addnext(new_tr)
    return table.rows[-1]


def insert_row_after(table, index: int):
    tr = table.rows[index]._tr
    new_tr = copy.deepcopy(tr)
    tr.addnext(new_tr)
    return table.rows[index + 1]


def insert_like(doc: Document, anchor_p: Paragraph, template_p: Paragraph, text: str) -> Paragraph:
    new_el = copy.deepcopy(template_p._p)
    anchor_p._p.addprevious(new_el)
    new_p = Paragraph(new_el, anchor_p._parent)
    set_para_text(new_p, text)
    return new_p


def main() -> int:
    doc = Document(str(TARGET))

    # ---------- 一、正文段落 ----------
    replace_para(
        doc,
        "已实现范围覆盖：用户认证",
        "已实现范围覆盖：用户认证、会议管理、材料上传解析与索引、会前准备、会中记录与问答、纪要、行动项与任务、未解决问题、会议模板、个人知识库、用户记忆、LLM BYOK 模型配置、音频上传/转写/分片边录边转、基于浏览器 File System Access API 的本地会议工作区（目录镜像与三方对账），以及 Agent 编排（意图路由、声明式工作流、确认门与会话持久化）、异步任务队列（async_jobs 与独立 worker）、AI 调用审计与 SSE 流式问答。技术栈与开发环境详见第二章。",
    )
    replace_para(
        doc,
        "围绕上述定位，年轮的主要工作包括",
        "围绕上述定位，年轮的主要工作包括：一是搭建前后端分离的单体后端与个人数据隔离边界，覆盖认证、会议、材料、记录、纪要、行动项、任务与问题的完整闭环；二是引入 RAG 检索、ASR 转写、BYOK 模型配置与 Agent 编排等 AI 能力，并以“候选—确认”机制约束 AI 输出落地；三是将权限下推、状态机、密钥加密、异步任务队列与音频分片工作流组织为可测试、可审计的工程闭环，并配套单元、集成、Mock 与浏览器端到端测试加以验证。",
    )
    replace_para(
        doc,
        "（1）后端环境：Python 3.13.16",
        "（1）后端环境：Python 3.13.3，框架与依赖包括 FastAPI 0.141.1、SQLAlchemy 2.1.1、Pydantic 2.13.5、uvicorn 0.54.0、httpx 0.28.1、Alembic 1.20.0、PyJWT 2.15.1、cryptography 50.0.2，测试与静态检查使用 pytest 与 ruff；版本以 backend/.venv 实测为准。",
    )
    replace_para(
        doc,
        "（3）数据与 AI 环境",
        "（3）数据与 AI 环境：数据库为 PostgreSQL 16 + pgvector（镜像 pgvector/pgvector:pg16），数据持久化于 pgdata 卷；AI 走 OpenAI 兼容的 chat/completions、embeddings、audio/transcriptions 接口，真实验证使用 GLM-4-Flash 云模型与本地 FunASR，异常路径由本地 Mock 服务覆盖。",
    )
    replace_para(
        doc,
        "（4）容器与端口",
        "（4）容器与端口：开发环境通过 docker compose 启动 db 5432、backend 8000、worker（同一后端镜像，python -m app.worker）、frontend 5173，可选 asr 10096，端口均绑定 127.0.0.1；隔离测试栈使用 backend 8010、frontend 5174、测试库 db-test 55432、Mock AI 9000。",
    )
    replace_para(
        doc,
        "（1）技术可行性",
        "（1）技术可行性：前后端分离单体栈成熟稳定，FastAPI、Vue、PostgreSQL 与 pgvector 均为通用开源技术；AI 调用经 OpenAI 兼容接口与统一客户端抽象，模型供应商可替换；检索、转写与结构化输出已通过 Mock 测试与真实服务双重验证（后端 745 项、前端 508 项、E2E 9 个 spec），本地 FunASR 可离线转写，关键技术路径在现有基线已跑通，无未验证的硬性技术依赖。",
    )
    replace_para(
        doc,
        "年轮的业务闭环可概括为主链",
        "年轮的业务闭环可概括为主链：认证 → 会议 → 材料上传解析 → RAG 检索 → 会前准备 → 会中记录与问答 → 纪要与行动项 → 个人任务 → 未解决问题。在此主链基础上，系统扩展了会议模板、按用途模型路由、个人知识库、记忆中心、本地工作区、音频处理、Agent 编排与异步任务，使闭环在“输入丰富度”“交互入口”和“输出可用性”三个方向上同时加强。",
    )
    replace_para(
        doc,
        "约束：MVP 阶段不引入 refresh token",
        "约束：MVP 阶段不引入 refresh token；后端 API 为单进程 uvicorn，材料解析、索引与转写等长任务由独立 worker 进程消费 async_jobs；前端运行 Vite 开发服务器；开发环境所有端口仅绑定 127.0.0.1。非目标：多租户组织协作、WebSocket 实时流式转写、实时语音对话、移动端原生应用；问答与会话的 SSE 流式返回已实现，不属于非目标。",
    )
    replace_para(
        doc,
        "系统为前后端分离的单体后端架构",
        "系统为前后端分离的单体后端架构，并包含一个独立的异步任务 worker 进程。前端只负责展示、交互与 API 调用，不直接访问数据库，也不持有任何模型密钥；后端路由层只处理 HTTP 请求、依赖注入与响应；编排层（app/agent）负责意图路由、声明式工作流与确认门，只编排、不写业务规则；业务规则下沉到服务层，查询与持久化收敛在仓储层；AI 能力层（LLM、Embedding、RAG、解析、转写）不写入会议 CRUD，业务服务通过 build_llm_client / build_embedding_client / TranscriptionClient 调用 AI 能力，形成“业务与 AI 分层隔离”的结构。同步请求之外，材料解析、索引与转写等长任务经 async_jobs 交由 worker 执行，问答与会话支持 SSE 流式返回。",
    )
    replace_para(
        doc,
        "如图 4-1 所示",
        "如图 4-1 所示，年轮分层架构的核心特征是客户端、接入层、编排层、业务服务、AI 能力与数据层之间职责单一，AI 能力层横向服务于多个业务服务而不反向侵入业务规则，异步执行由独立 worker 承担。",
    )
    replace_para(
        doc,
        "该图自上而下展示前端",
        "该图自上而下展示客户端、接入层、异步执行、编排层、业务服务、数据访问、AI 能力、文件存储与数据库的分层职责，以及对外部 LLM / Embedding / ASR 与本地 FunASR 的调用关系。",
    )
    replace_para(
        doc,
        "后端按业务领域划分为 16 个路由模块",
        "后端按业务领域划分为 19 个路由模块（api/v1/ 排除 __init__.py 与聚合入口 router.py，含 health），每个模块对应一组相关功能与一个后端路由文件；路由层只处理 HTTP 请求与依赖注入，业务规则下沉到服务层，查询与持久化收敛在仓储层。各功能模块与后端路由模块的对应关系如下表所示。",
    )
    replace_para(
        doc,
        "系统共 16 张 ORM 表",
        "系统共 23 张 ORM 表，按归属关系分为五组：会议主线表以 meetings 为中心，关联材料、记录、音频、纪要、行动项与问题；检索表保存材料与知识库向量分块；运行时表记录异步任务与 AI 调用审计；Agent 表保存会话、消息、运行轨迹与确认门待办；配置与身份表保存用户、记忆与 BYOK 模型配置。表名与业务用途如下表所示。",
    )
    replace_para(doc, "该表列出 16 张 ORM 表及其业务用途", "该表列出 23 张 ORM 表及其业务用途。")
    replace_para(
        doc,
        "（3）向量列与检索索引",
        "（3）向量列与检索索引：document_chunks 与 knowledge_chunks 保存 1024 维 embedding 向量列，并建立 pgvector HNSW 余弦索引（迁移 0031，m=16、ef_construction=64）；查询期以 ef_search=40 控制召回，SQLite 测试环境自动回退为应用层余弦。检索先在 SQL 层按 user_id 与 scope 过滤，再按 cosine_distance 取近邻，按 rag_ann_oversample=4 过采样、候选上限 200，阈值过滤后截断 top_k。",
    )
    replace_para(
        doc,
        "为便于评审复现",
        "为便于评审复现，年轮的模块统计采用明确的排除规则。API Router 共 19 个（api/v1/ 排除 __init__.py 与 router.py，含 health）；HTTP 路由装饰器 102 个（GET 36 / POST 43 / PATCH 10 / PUT 3 / DELETE 10），加上 main.py 的 GET /health 合计 103 个；ORM 表 23 个；Alembic 迁移 33 个，head 为 0033_agent_pending_unique；services 23 个、repositories 19 个（均排除 __init__.py）。",
    )
    replace_para(
        doc,
        "年轮最具架构代表性的数据流",
        "年轮最具架构代表性的数据流是会议问答的 RAG 流程。其核心设计不是“先向量检索再过滤”，而是 SQL 先按 user_id 与 scope 过滤候选分块，再由 pgvector HNSW 按余弦距离取近邻；SQLite 测试环境自动回退为应用层余弦。检索范围按 scope 分为三类：",
    )
    replace_para(
        doc,
        "两条检索泳道",
        "两条检索泳道各自取回候选分块后，按 1 - cosine_distance 换算相似度分数，经 top_k=5、min_score=0.3 筛选；top1 低于 0.6 时交 LLM Judge 复核，判定无关则整体拒答。分块与会议记录（不入向量索引，候选池为最近 ≤20 条 / 8000 字，按问题相关性筛选）、用户记忆共同组装 Prompt，调用 LLM 生成带 sources 的回答；无片段且无记录时返回“证据不足”，确认后可走联网检索补救，不编造答案。",
    )
    replace_para(
        doc,
        "如图 4-2 所示",
        "如图 4-2 所示，会议问答从用户问题、scope 分流、SQL 权限下推、Query Embedding、pgvector HNSW 近邻排序、Top-K 与相关性复核到 Prompt 组装与 LLM 流式调用的完整链路，虚线表示 scope 分支、证据不足分支与确认后联网。",
    )
    replace_para(
        doc,
        "该图展示用户问题经 scope 分流",
        "该图展示用户问题经 scope 分流、SQL 权限下推、向量编码、HNSW 近邻排序、Top-K 与 Judge 复核到 Prompt 组装与 LLM 回答的完整 RAG 链路。",
    )
    replace_para(
        doc,
        "这一数据流的关键收益",
        "这一数据流的关键收益在于：越权分块在 SQL 层就被排除，不会进入候选集；会议材料与个人知识库通过 scope 参数隔离，临时材料不会污染长期知识库；来源可回溯，回答可附带分块与来源会议/文档标识。规模化代价是 HNSW 与权限过滤叠加会损失部分召回，因此以 4 倍过采样与 200 条候选上限补偿，并以 ef_search 调节召回与延迟；候选集不再全表拉取。",
    )
    replace_para(
        doc,
        "年轮对关键实体采用显式状态机约束",
        "年轮对关键实体采用显式状态机约束，避免 AI 输出或前端操作绕过业务规则。会议只有 scheduled → archived，归档后写操作返回 409；材料为 uploaded → processing → processed / failed，failed 可经 POST /materials/{id}/retry 重新解析（异步受理返回 202），也可重新上传；音频为 uploaded → processing → transcribed / failed → confirmed，confirmed 要求存在转写文本，failed 可经 retry 重新进入 processing，已确认不可再重试或删除；准备稿为 generating → draft / failed → confirmed，异步生成先落 generating 占位行，失败标 failed 可重新生成，纪要沿 draft → confirmed，确认后生效；行动项为 pending_confirmation → confirmed → converted，仅已确认可转任务，已转换不可删除；任务为 todo → in_progress / completed / cancelled，in_progress 可回到 todo 或完成/取消，completed 可撤回 todo，cancelled 为终态，非法流转由后端 _ALLOWED_TRANSITIONS 硬约束返回 409；问题为 open → resolved / cancelled。",
    )
    replace_para(
        doc,
        "会议管理提供创建、查询与归档",
        "会议管理提供创建、查询与归档；归档后写操作由 meeting_service 返回 409。材料上传支持 pdf / docx / txt，单文件 ≤20 MB（MAX_UPLOAD_MB），流程为 uploaded → processing → processed / failed：解析后按句子边界切分（800 字 / overlap 120），经 Embedding 批量 ≤16 向量化后写入 document_chunks；同内容文件按 content_hash 与索引指纹复用分块，跳过重复解析与向量化。失败置 failed 并保留记录、原文件与可重试入口，可经 POST /materials/{material_id}/retry 重新解析（仅 failed 可重试；开启异步任务时返回 202 并由 worker 执行），也可重新上传。数据模型上，meetings(status)、meeting_materials(processing_status, parse_error)、document_chunks(embedding) 共同支撑材料从上传到可检索的完整链路。",
    )
    replace_para(
        doc,
        "会前准备由材料与用户记忆生成准备稿",
        "会前准备由材料与用户记忆生成准备稿，异步受理先落 generating 占位行，成功后转 draft，失败标 failed 可重新生成，确认后生效。会议问答的核心是 scope 选择：current_meeting（当前会议材料）、current_and_history（在当前会议材料基础上叠加本人全部历史会议材料）或 knowledge_base（个人知识库）。检索结果与会议记录、用户记忆组装后调用 LLM，返回 answer + sources，并支持 POST /meetings/{id}/chat/stream 的 SSE 增量返回；无证据时同步问答直接拒答，Agent 入口则先请求联网确认，批准后检索并标注“仅供参考”，拒绝则拒答。整理链支持 organize / summary / brief / polish，其中 summary / polish 要求严格 JSON；_resolve_organize_transcripts 采用三级回退：text > audio > record > 最近记录，保证整理链在材料不完整时仍可工作。记录不进入向量索引，而是以最近 ≤20 条 / 8000 字作为直接上下文注入，避免索引噪声并保留近期对话的完整性。",
    )
    replace_para(
        doc,
        "纪要按照模板生成",
        "纪要按照模板生成，状态为 draft → confirmed，模板内置 10 种并支持自定义（docx / txt / md，内容 ≤20000 字），支持分类与纯文本模板。行动项的完整闭环为：从记录中提取候选（pending_confirmation）→ 用户确认（confirmed）→ 显式转任务（converted）。action_id 唯一保证转任务幂等，已转换行动项不可删除；task_service 的 _ALLOWED_TRANSITIONS 对任务状态流转做硬约束，非法流转返回 409。这条链路是年轮“AI 只产候选、不经确认不落地”原则最集中的体现。",
    )
    replace_para(
        doc,
        "本地工作区使用 File System Access API",
        "本地工作区使用 File System Access API（showDirectoryPicker + requestPermission），目录句柄存入 IndexedDB，写入由前端发起，权限过期可重新授权；浏览器不支持时给出明确降级提示。当前版本已实现三方对账：本地目录快照、远端会议快照与本地基线清单（.openmind/manifest.json）比对，下载、上传、覆盖与删除均需用户确认；创建类写入带 client_op_id 幂等键，更新带 expected_updated_at 乐观锁，冲突返回 409（SYNC_CONFLICT），不静默覆盖用户文件。E2E 覆盖不支持浏览器的降级路径与对账冲突，真实目录授权与写入仍需人工验收。",
    )
    replace_para(
        doc,
        "工作区定位为前端侧的本地镜像落盘",
        "工作区定位为前端侧的本地镜像，与后端 storage 目录分工：后端 storage 保存服务端处理所需的会议材料、音频与模板文件，本地工作区则把用户确认后的资料、纪要与录音按目录结构镜像到浏览器授权的本地文件夹，供离线查阅并支持双向同步。镜像目录按「OpenMIND / 会议分类 / 会议标题 / 资料、纪要、录音」组织，目录句柄在会话间持久化，权限过期可一键重新授权；未连接或写入失败时返回跳过或失败状态，不阻断会议主流程。",
    )
    replace_para(
        doc,
        "LLMClient 统一封装",
        "LLMClient 统一封装 chat / astream_chat / astream_chat_events / chat_json / probe / list_models，生成参数由场景注册表（ai/scenes.py）统一：默认 temperature=0.2、单次超时 60 s，纪要场景 120 s、意图路由 3 s、RAG Judge 30 s。调用最多 3 次尝试，指数退避 1 s / 3 s 封顶并叠加抖动，且按幂等性分级：chat 补全与 ASR 的读超时、传输中断不重传，避免重复计费；全局 deadline 90 s 约束含重试的总耗时，单 provider 并发闸门 8 路，连续 5 次失败开启 30 s 熔断，发送前按场景做输入 token 预检，超限返回 MODEL_INPUT_TOO_LONG。配置解析由 resolve_model_config 完成：LLM 取用户配置（Fernet 解密），仅当 ALLOW_GLOBAL_FALLBACK=true 时，未配置字段才回退全局；用途模型（preparation / chat / minutes / extraction）与请求级 model_override 只覆盖模型名，不改变 api_base / api_key；Embedding 始终取服务端配置。保存前对 LLM 执行 probe() 连通性校验，遇 429 视为密钥有效放行并返回 llm_probe_verified=false，避免限流被误判为密钥失效；服务商 GET /models 拉取模型清单供选择；每次调用写入 ai_call_logs 审计模型、耗时、token 与成本估算。",
    )
    replace_para(
        doc,
        "Embedding 维度固定为 1024",
        "Embedding 维度固定为 1024，批量 ≤16，单批超时 30 s，3 次尝试，维度不符即报错以保证索引一致性。RAG 采用“SQL 先过滤、pgvector HNSW 再排序”：先按 user_id 与 scope 限定候选分块，再由 cosine_distance 取近邻（ef_search=40、过采样 4 倍、候选上限 200），按 1 - cosine_distance 换算分数后以 top_k=5、min_score=0.3 截断；top1 低于 0.6 时交 LLM Judge 复核，判定无关则拒答；SQLite 测试环境回退应用层余弦。切分粒度为 800 字、重叠 120 字，按句子边界切分，避免语义截断。会议记录不进入向量索引，而是作为直接上下文注入（最近 ≤20 条 / 8000 字，按问题相关性筛选）；用户记忆通过 memory_context_for(..., 'chat') 按用途注入。问答支持 SSE 流式输出，思考链与 sources 增量下发。",
    )
    replace_para(
        doc,
        "Prompt 集中于 ai/prompts/",
        "Prompt 集中于 ai/prompts/，按用途拆分：chat / prepare / minutes / extract_action_items / extract_issues / organize / brief / quick / template_draft / intent，RAG Judge 的判定提示词内联在 ai/rag/relevance.py，整理链使用 organize（OrganizeTask：organize / summary / brief / polish）。chat_json 使用 Pydantic 校验；整理链的 summary / polish 要求严格 JSON，_parse_structured 对代码块与首尾括号做容错剥离后重试。结构化输出只约束格式，不保证事实正确，因此年轮统一采用“候选—确认”分离：行动项、问题、纪要均先产候选，经用户确认后才落库或转任务。",
    )
    replace_para(
        doc,
        "代码基线为 main @ 8953907",
        "代码基线为 main @ d8b7986（2026-11-16），下列测试结果与第四章统计均基于该基线；后端与前端为最新全量记录，E2E 的连续 3 轮记录来自 8 个既有 spec，当前代码另增 live-recording 等用例。测试分四类环境：",
    )
    replace_para(
        doc,
        "（1）容器单元/接口测试",
        "（1）容器单元/接口测试：后端 Python 3.13.3 + pytest + SQLite 内存库并 monkeypatch Embedding，命令 python -m pytest；前端 Node v22.23.2 / Vitest 2.1.9，命令 npm run test。",
    )
    replace_para(
        doc,
        "（2）隔离测试栈",
        "（2）隔离测试栈：后端 8010、前端 5174、测试库 db-test 55432、Mock AI 9000；PostgreSQL 16 + pgvector（pgvector/pgvector:pg16 镜像）为该栈实测版本，本地 OpenAI 兼容 Mock LLM/Embedding/ASR，编排见 tests/compose.test.yml 与 tests/README.md。",
    )
    replace_para(
        doc,
        "E2E 共 8 个 spec / 8 个 case",
        "E2E 共 9 个 spec / 14 个 case，覆盖 core-flow、ai-flow、audio-flow、model-settings、local-workspace、auth-flow、minutes-flow、task-closure 与 live-recording；其中 8 个既有 spec 连续 3 轮 8/8 通过，0 failed、0 skipped，未使用 test.skip、test.fixme、固定 sleep 或空断言；新增的 live-recording、local-workspace 对账与 model-settings 用例需在真实模型/ASR 环境复跑。",
    )
    replace_para(
        doc,
        "（1）双来源权限下推 RAG",
        "（1）双来源权限下推 RAG。传统 RAG 常见做法是先向量检索再过滤，越权分块可能进入候选集，临时材料也可能污染长期知识库。年轮的机制是 SQL 先按 user_id 过滤，材料经 meetings.user_id（当前会议再叠加 meeting_id），知识库经 knowledge_documents.user_id，再由 pgvector HNSW 按余弦距离取近邻（SQLite 测试环境回退应用层余弦），并通过 scope 区分 current_meeting / current_and_history / knowledge_base。价值在于越权数据在 SQL 层被排除，材料与知识库互不污染，来源可回溯。验证方面，AI Mock 22/22、PostgreSQL 集成、E2E 问答来源均已覆盖。",
    )
    replace_para(
        doc,
        "（5）协议抽象与 Mock 测试",
        "（5）协议抽象与 Mock 测试。无真实模型/数据库时 AI 链路难测。年轮通过 httpx.MockTransport 注入传输层、Retriever Protocol 抽象检索器，使错误码、重试、结构化输出可重复测试；Agent 工具注册表同样以纯函数封装 services 与 ai，可注入 Mock。后端 pytest 745 项中包含相关 Mock 用例。",
    )
    replace_para(
        doc,
        "（6）本地工作区",
        "（6）本地工作区：通过 File System Access API 让文件可由用户自行落盘，已实现目录选择/授权、manifest 三方对账、client_op_id 幂等与 expected_updated_at 乐观锁，冲突返回 409 而非静默覆盖；E2E 覆盖浏览器不支持时的降级与对账冲突，真实目录授权仍需人工验收。",
    )
    replace_para(
        doc,
        "截至当前版本",
        "截至当前版本，年轮已覆盖从认证、会议、材料、检索到准备、记录问答、纪要、行动项、任务与问题的个人会议闭环，并配套模板、知识库、记忆、本地工作区、音频处理、Agent 编排、异步任务与 AI 调用审计能力。下表从模块规模、自动化测试、真实数据库集成、Mock 全链路、安全配置校验与浏览器端到端等维度汇总可复现的成果指标，作为后续演进的基线。",
    )
    replace_para(
        doc,
        "年轮当前的核心竞争力",
        "年轮当前的核心竞争力可概括为六个关键词：个人数据隔离、SQL 权限下推 + HNSW 检索、BYOK + 密钥治理、候选—确认—转任务、Agent 编排与确认门、分片边录边转。这些机制共同构成一个可演示、可复现、可审计的个人会议 AI 工程闭环，并为下一阶段生产化与规模化预留了演进接口。",
    )
    replace_para(
        doc,
        "（1）API Router 共 16 个",
        "（1）API Router 共 19 个：backend/app/api/v1/ 排除 __init__.py 与 router.py，含 health。",
    )
    replace_para(
        doc,
        "（2）HTTP 路由装饰器 76 个",
        "（2）HTTP 路由装饰器 102 个（GET 36 / POST 43 / PATCH 10 / PUT 3 / DELETE 10），加上 main.py 的 GET /health 合计 103 个。",
    )
    replace_para(
        doc,
        "（3）ORM 表 16 个",
        "（3）ORM 表 23 个；Alembic 迁移 33 个，head 为 0033_agent_pending_unique；services 23 个、repositories 19 个（均排除 __init__.py）。",
    )
    replace_para(
        doc,
        "（4）测试统计",
        "（4）测试统计：后端 pytest 745 项通过 / 5 跳过；前端 Vitest 92 个测试文件 / 508 用例；Playwright E2E 9 spec / 14 case。",
    )
    replace_para(
        doc,
        "API 共 16 个路由模块",
        "API 共 19 个路由模块，合计 103 个 HTTP 端点（含 main.py 的 GET /health）。各模块业务职责如下。",
    )
    replace_para(doc, "该表列出 16 个路由模块及其业务职责", "该表列出 19 个路由模块及其业务职责。")
    replace_para(
        doc,
        "年轮在 LLM、Embedding",
        "年轮在 LLM、Embedding、RAG、ASR、Agent 编排、结构化输出与模型配置七个能力点上做了明确的取舍，优先保障“供应商可替换、权限不下推给模型、失败可判别、成本可归属”。",
    )

    # ---------- 二、表格 ----------
    # 2-1 技术栈
    t = table_with(doc, "技术", "版本")
    set_cell(row_with(t, "后端").cells[2], "0.141.1 / 2.1.1 / 2.13.5 / 0.54.0")
    set_cell(row_with(t, "后端工具").cells[2], "0.28.1 / 1.20.0 / 2.15.1 / 50.0.2 / 3.13.3")

    # 3-1 非功能需求：性能证据
    t = table_with(doc, "类别", "要求")
    set_cell(
        row_with(t, "性能").cells[2],
        "top_k=5、min_score=0.3；pgvector HNSW（ef_search=40）；Embedding 批量 ≤16、单批超时 30 s；LLM 默认超时 60 s、最多 3 次尝试",
    )

    # 4-1 分层职责：新增编排层与异步执行
    t = table_with(doc, "目录", "职责")
    idx = next(i for i, r in enumerate(t.rows) if r.cells[0].text.strip() == "路由层")
    r1 = insert_row_after(t, idx)
    set_row(r1, ["编排层", "backend/app/agent/", "意图路由、声明式工作流、工具与确认门", "只编排，不写业务规则与 SQL"])
    r2 = insert_row_after(t, idx + 1)
    set_row(r2, ["异步执行", "backend/app/worker.py", "认领 async_jobs、执行解析/索引/转写等长任务", "复用 services / repositories，不重复业务逻辑"])

    # 4-2 功能模块与路由：拆分纪要/模板，补 Agent / jobs / metrics
    t = table_with(doc, "功能", "后端路由模块")
    idx = next(i for i, r in enumerate(t.rows) if r.cells[0].text.strip() == "纪要")
    row = t.rows[idx]
    set_row(row, ["纪要", "生成 / 确认", "minutes"])
    r_new = insert_row_after(t, idx)
    set_row(r_new, ["模板", "内置模板、自定义模板增删查", "meeting_templates"])
    for values in [
        ["Agent 编排", "会话、单轮对话、确认门、运行记录", "agent"],
        ["作业", "异步任务查询与状态跟踪", "jobs"],
        ["运维指标", "运维指标与 AI 审计导出", "metrics"],
    ]:
        set_row(append_row(t), values)

    # 4-3 数据库表清单：模板数量与运行时 / Agent 表
    t = table_with(doc, "表名", "业务用途")
    set_cell(row_with(t, "meeting_templates").cells[1], "会议纪要模板（内置 10 种 + 自定义）")
    for values in [
        ["async_jobs", "异步任务队列（pending → running → succeeded / failed）"],
        ["ai_call_logs", "AI 调用审计（模型、耗时、token 与成本估算）"],
        ["agent_sessions", "Agent 会话（页面 / 会议归属与状态）"],
        ["agent_messages", "Agent 会话消息（用户与助手角色）"],
        ["agent_runs", "单轮运行记录（意图、状态、预算与错误）"],
        ["agent_run_steps", "运行步骤轨迹（工具、耗时与结果摘要）"],
        ["agent_pending_actions", "确认门待办（pending → approved / rejected / expired）"],
    ]:
        set_row(append_row(t), values)

    # 4-4 状态流转
    t = table_with(doc, "实体", "状态流转")
    set_row(row_with(t, "材料"), ["材料", "uploaded → processing → processed / failed", "failed 可 retry 重新解析，也可重新上传"])
    set_row(row_with(t, "音频"), ["音频", "uploaded → processing → transcribed / failed → confirmed", "confirmed 需有转写文本；failed 可 retry；已确认不可重试/删除"])
    set_row(row_with(t, "纪要 / 准备稿"), ["纪要 / 准备稿", "generating → draft / failed → confirmed（纪要 draft → confirmed）", "生成失败可重新生成；经用户确认后生效"])
    set_row(row_with(t, "行动项"), ["行动项", "pending_confirmation → confirmed → converted", "仅已确认可转任务；已转换不可删除"])
    set_row(row_with(t, "任务"), ["任务", "todo → in_progress / completed / cancelled；in_progress → todo / completed / cancelled；completed → todo", "cancelled 为终态；非法流转 409"])

    # 6-1 AI 选型比较
    t = table_with(doc, "采用方案", "选择理由与收益")
    set_row(row_with(t, "LLM"), ["LLM", "OpenAI 兼容，统一 LLMClient", "事实标准、供应商可替换、客户端统一", "依赖上游稳定性；长回答受单次超时约束"])
    set_row(row_with(t, "RAG"), ["RAG", "SQL 权限下推 + pgvector HNSW", "越权数据不入应用层，SQL 过滤可测，近邻检索可控延迟", "HNSW 与权限过滤叠加会损失部分召回，需过采样补偿"])
    set_row(
        append_row(t),
        ["Agent 编排", "规则优先 + LLM 兜底意图路由；声明式工作流 + 确认门", "自然语言入口可审计，副作用不越权", "依赖 LLM 判意图时受 3 s 超时与规则覆盖范围限制"],
    )

    # 6-2 错误码
    t = table_with(doc, "故障", "错误码")
    for values in [
        ["输入超限", "MODEL_INPUT_TOO_LONG(413)", "不重试；降级链可切换更大上下文模型"],
        ["输出截断", "MODEL_OUTPUT_TRUNCATED(502)", "不重试；提高输出上限或拆分请求"],
        ["内容拦截", "MODEL_CONTENT_FILTERED(422)", "不重试；提示调整表述"],
        ["熔断打开", "MODEL_UPSTREAM_UNAVAILABLE(503)", "可切备用模型；熔断窗口 30 s 后重试"],
    ]:
        set_row(append_row(t), values)

    # 7-1 测试结果
    t = table_with(doc, "检查项", "结果")
    set_row(row_with(t, "单元 / 接口"), ["单元 / 接口", "后端 pytest", "745 passed / 5 skipped / 0 failed；最新全量记录"])
    set_row(row_with(t, "单元 / 组件"), ["单元 / 组件", "前端 Vitest", "92 files / 508 passed；最新全量记录"])
    set_row(row_with(t, "真实数据库"), ["真实数据库", "PostgreSQL 集成", "通过；ORM 23/23；重启持久性通过"])
    set_row(row_with(t, "浏览器 E2E"), ["浏览器 E2E", "Playwright", "9 spec / 14 case；8 个既有 spec 连续 3 轮通过，新增 6 个 case 待真实模型/ASR 环境复跑"])

    # 9-1 成果指标
    t = table_with(doc, "指标", "数值")
    set_cell(row_with(t, "后端 Router / HTTP 路由").cells[1], "19 / 103")
    set_cell(row_with(t, "ORM 表 / 迁移").cells[1], "23 / 33（head 0033_agent_pending_unique）")
    set_cell(row_with(t, "后端测试").cells[1], "745 项通过 / 5 跳过")
    set_cell(row_with(t, "前端测试").cells[1], "508 项通过（92 个测试文件）")
    set_cell(row_with(t, "真实 PostgreSQL 集成").cells[1], "通过；ORM 23/23；重启持久性通过")
    set_cell(row_with(t, "AI / 音频 / 安全 / SSRF / Fallback").cells[1], "22/22、17/17、14/14、6/6、4/4（既有脚本）")
    set_cell(row_with(t, "浏览器 E2E").cells[1], "9 spec / 14 case；8 个既有 spec 连续 3 轮通过")
    set_cell(row_with(t, "真实服务").cells[1], "GLM-4-Flash 真实调用曾成功（历史基线记录，本轮未复跑）")
    set_cell(
        row_with(t, "核心闭环").cells[1],
        "认证 → 会议 → 材料 → RAG → 准备 → 记录/问答 → 纪要/行动项 → 任务 → 问题，及 Agent 编排、异步任务、审计、模板、知识库、记忆、工作区、音频",
    )

    # 9-2 路线
    t = table_with(doc, "阶段", "目标")
    set_cell(row_with(t, "短期").cells[1], "生产化部署（TLS / Nginx / 前端静态托管 / 多副本 worker）、监控告警与备份恢复、RAG 评测集与阈值调优")
    set_cell(row_with(t, "中期").cells[1], "检索重排序与混合检索、扫描件 OCR、ASR 实时流式转写、客户端体验优化")
    set_cell(row_with(t, "长期").cells[1], "本地大模型替代、私有化一体机、企业知识库与多租户")

    # B-1 API 模块
    t = table_with(doc, "路由模块", "业务职责")
    set_cell(row_with(t, "templates").cells[0], "meeting_templates")
    for values in [
        ["agent", "Agent 会话、单轮对话、确认门与运行记录"],
        ["jobs", "异步任务查询与状态跟踪"],
        ["metrics", "运维指标与 AI 审计导出"],
    ]:
        set_row(append_row(t), values)

    # ---------- 三、新增 5.8 Agent 编排与会话 ----------
    anchor = next(p for p in doc.paragraphs if p.text.strip().startswith("第六章 AI 技术方案"))
    head_tpl = next(p for p in doc.paragraphs if p.text.strip() == "5.7 模型配置")
    body_tpl = next(p for p in doc.paragraphs if p.text.strip().startswith("模型配置支持 LLM BYOK"))
    insert_like(doc, anchor, head_tpl, "5.8 Agent 编排与会话")
    insert_like(
        doc,
        anchor,
        body_tpl,
        "Agent 编排层（app/agent/）位于接入层与业务服务之间，负责把自然语言请求路由到确定性能力，不直接写业务表。会话与消息持久化在 agent_sessions / agent_messages，单轮执行记录在 agent_runs / agent_run_steps，需要用户批准的副作用记录在 agent_pending_actions；接口共 15 个，覆盖会话创建/查询/更新/删除、消息与待办列表、单轮同步与 SSE 流式、批准/拒绝、运行详情/步骤与取消。",
    )
    insert_like(
        doc,
        anchor,
        body_tpl,
        "意图路由按“显式覆盖 → 规则 → LLM 兜底 → 安全回退”四级执行：规则层覆盖纪要生成、行动项提取、问题提取、会前速览、会前准备、记录整理、知识库检索、文件生成、联网检索、转写与帮助等高频表达，命中即返回且不产生模型调用；规则未命中时才走一次温度 0、超时 3 s 的 LLM 分类，失败、超时或输出非法一律回退 chat。当前登记两条声明式工作流：web_fallback（检索无证据 → 请求联网确认 → 批准后检索并标注“仅供参考”，拒绝则拒答）与 transcribe_to_minutes（读取音频 → 转写 → 确认门 → 生成 draft 纪要 → 可选行动项）。工作流以条件边集中声明分支，步骤自带最大尝试次数与退避。",
    )
    insert_like(
        doc,
        anchor,
        body_tpl,
        "确认门把有副作用的步骤与对话解耦：工具遇到需确认的动作时抛出 WaitForConfirmation，服务端落 agent_pending_actions 并返回 pending_action_id，批准后按原 payload 恢复执行，拒绝则终止。运行以 AGENT_MAX_STEPS=20 与墙钟 600 s 双预算约束，超限或取消落 agent_runs 的终态与错误字段，不写假消息；整个编排只调用 services 与 ai，权限校验仍由被调用的 service 完成，因此自然语言入口不绕过既有权属与状态机。",
    )

    # ---------- 四、新增 8.1 第（6）个创新点，原（6）顺延 ----------
    anchor = next(p for p in doc.paragraphs if p.text.strip().startswith("（6）模型探测的 429 容错"))
    insert_like(
        doc,
        anchor,
        body_tpl,
        "（6）Agent 编排与确认门。自然语言入口常以“让 AI 直接执行”换取便利，代价是越权写入与不可审计。年轮把入口与执行分离：意图路由四级判定（显式覆盖、规则、LLM 兜底、安全回退），只有需要副作用时才进入声明式工作流；联网检索、转写落库等动作先落 pending_action 等用户批准，批准后按原参数恢复，拒绝即终止；运行受 20 步与 600 s 双预算约束，过程写入 agent_runs / agent_run_steps 可回放。价值在于保留自然语言入口的同时，AI 仍不能自行决定写库。验证由后端 agent 用例与 E2E 覆盖确认门批准/拒绝与 SSE 增量。",
    )
    set_para_text(
        anchor,
        "（7）模型探测的 429 容错：429 视为密钥有效放行并标记 llm_probe_verified=false，避免限流误判为密钥无效而阻塞配置保存。",
    )

    # ---------- 五、替换三张图示 ----------
    widths = [shape.width for shape in doc.inline_shapes]
    pic_paras = [p for p in doc.paragraphs if p._element.findall(".//" + qn("w:drawing"))]
    if len(pic_paras) != 4:
        raise RuntimeError(f"图片段落数量异常：{len(pic_paras)}")
    replacements = {0: (ARCH_PNG, widths[0]), 1: (RAG_PNG, widths[1]), 3: (DEPLOY_PNG, widths[3])}
    for i, (png, width) in replacements.items():
        p = pic_paras[i]
        for child in list(p._p):
            if child.tag != qn("w:pPr"):
                p._p.remove(child)
        p.add_run().add_picture(str(png), width=Emu(int(width)))

    doc.save(str(TARGET))
    print("OK saved", TARGET)
    return 0


if __name__ == "__main__":
    sys.exit(main())
