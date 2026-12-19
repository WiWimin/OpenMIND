# 年轮（OpenMIND）项目技术文档

第一章 项目概述

项目年轮，取自树木逐年生长的同心年轮，环纹层层累积、有据可溯，象征会议知识的沉淀过程。日常会议信息零散存于录音、笔记和各类材料中，纪要、待办整理依赖人工，信息沉淀存在断点。年轮作为个人 AI 会议助理，接入录音、文档等会议素材，自动生成结构化纪要、行动项与问题清单，支持带来源的资料问答，将碎片化的会议讨论，持续沉淀为可确认、可流转、可回溯的个人知识资产。

1.1 目标用户与核心场景

目标用户为需要频繁开会的个人用户，系统以用户数据隔离为边界。核心场景：会前上传资料并生成准备稿；会中记录要点、分片边录边转并就材料问答；会后生成纪要、提取候选行动项并转为个人任务；通过个人知识库与用户记忆辅助后续会议。

1.2 建设范围

已实现范围覆盖：用户认证、会议管理、材料上传解析与索引、会前准备、会中记录与问答、纪要、行动项与任务、未解决问题、会议模板、个人知识库、用户记忆、LLM BYOK 模型配置、音频上传/转写/分片边录边转，以及基于浏览器 File System Access API 的本地会议工作区。技术栈与开发环境详见第二章。

1.3 主要工作与文档结构

围绕上述定位，年轮的主要工作包括：一是搭建前后端分离的单体后端与个人数据隔离边界，覆盖认证、会议、材料、记录、纪要、行动项、任务与问题的完整闭环；二是引入 RAG 检索、ASR 转写与 BYOK 模型配置等 AI 能力，并以“候选—确认”机制约束 AI 输出落地；三是将权限下推、状态机、密钥加密与音频分片工作流组织为可测试、可审计的工程闭环，并配套单元、集成、Mock 与浏览器端到端测试加以验证。

本文档按“概述—技术与环境—需求—设计—实现—AI 方案—测试部署—创新点—总结”的顺序展开：第一章概述项目定位、范围与主要工作；第二章说明相关技术栈与开发运行环境；第三章从可行性、功能与非功能需求及约束边界展开需求分析；第四章给出架构、业务模块、数据库表与详细设计；第五章介绍核心功能的实现主线；第六章说明 AI 技术选型、集成方式与优化策略；第七章描述测试环境、结果与部署拓扑；第八章归纳技术与应用创新点；第九章总结完成情况并给出后续规划；附录提供统计口径、API 模块端点与测试执行记录。

第二章 相关技术与开发环境

本章说明项目所采用的主要技术栈，以及开发、测试与运行所依赖的环境、工具链与容器编排配置，作为后续需求分析与系统设计的技术底座。

2.1 相关技术与技术栈

表 2-1 技术栈

| 层 | 技术 | 版本 |
| --- | --- | --- |
| 前端 | Vue / Vite / TypeScript / Pinia / vue-router | 3.5.43 / 5.4.21 / 5.6.3 / 2.3.1 / 4.6.4 |
| 前端工具 | axios / Vitest / Playwright / Node | 1.20.0 / 2.1.9 / 1.64.1 / v22.23.2 |
| 后端 | FastAPI / SQLAlchemy / Pydantic / uvicorn | 0.150.0 / 2.1.5 / 2.14.1 / 0.54.0 |
| 后端工具 | httpx / Alembic / PyJWT / cryptography / Python | 0.28.1 / 1.20.0 / 2.15.1 / 50.0.2 / 3.13.16 |
| 数据 | PostgreSQL 16 + pgvector / pgdata 数据卷 | — |
| AI | OpenAI 兼容（chat/completions、embeddings、audio/transcriptions、models） | — |

该表列出前端、后端、数据与 AI 各层采用的主要技术及版本。

从技术选型可以看出，年轮刻意保持“轻单体后端 + 清晰 AI 能力层”的结构：FastAPI 提供同步 HTTP 接口，SQLAlchemy 负责持久化，pgvector 承载向量列，AI 调用通过统一客户端抽象，避免业务代码与具体模型供应商耦合。

注：backend/requirements.txt 采用 >= 宽松约束、未提供锁定文件，复现时以实测环境为准。

2.2 开发环境

项目开发与验证所使用的运行时、框架、数据库、AI 服务与容器编排环境如下。

（1）后端环境：Python 3.13.16，框架与依赖包括 FastAPI 0.150.0、SQLAlchemy 2.1.5、Pydantic 2.14.1、uvicorn 0.54.0、httpx 0.28.1、Alembic 1.20.0、PyJWT 2.15.1、cryptography 50.0.2，测试与静态检查使用 pytest 与 ruff。

（2）前端环境：Node v22.23.2，框架与依赖包括 Vue 3.5.43、Vite 5.4.21、TypeScript 5.6.3、Pinia 2.3.1、vue-router 4.6.4、axios 1.20.0，测试使用 Vitest 2.1.9 与 Playwright 1.64.1。

（3）数据与 AI 环境：数据库为 PostgreSQL 16.15 + pgvector 0.8.7，数据持久化于 pgdata 卷；AI 走 OpenAI 兼容的 chat/completions、embeddings、audio/transcriptions 接口，真实验证使用 GLM-4-Flash 云模型与本地 FunASR，异常路径由本地 Mock 服务覆盖。

（4）容器与端口：开发环境通过 docker compose 启动 db 5432、backend 8000、frontend 5173，可选 asr 10096，端口均绑定 127.0.0.1；隔离测试栈使用 backend 8010、frontend 5174、测试库 db-test 55432、Mock AI 9000。

第三章 需求分析

项目概述明确了年轮“个人会议助理”的定位与范围。本章先从技术、经济、操作三个维度论证可行性，再梳理功能需求与非功能需求，并明确约束、非目标与权限边界，为后续系统设计提供依据。

3.1 可行性研究

从技术、经济与操作三个维度对项目落地条件进行评估，结论是当前方案在现有开发与运行条件下可行。

（1）技术可行性：前后端分离单体栈成熟稳定，FastAPI、Vue、PostgreSQL 与 pgvector 均为通用开源技术；AI 调用经 OpenAI 兼容接口与统一客户端抽象，模型供应商可替换；检索、转写与结构化输出已通过 Mock 测试与真实服务双重验证（后端 350 项、前端 449 项、E2E 8/8 通过），本地 FunASR 可离线转写，关键技术路径在现有基线已跑通，无未验证的硬性技术依赖。

（2）经济可行性：MVP 阶段不引入商业组件与授权费用，开发与测试工具链均为开源或免费；LLM/Embedding 采用 BYOK，调用成本由密钥持有方承担，默认关闭全局回退；本地 FunASR 路径不出网，不产生外部调用费用；部署基于单套 docker compose，无需独立向量数据库或集群投入。

（3）操作可行性：面向个人用户，采用浏览器 B/S 形态，无需安装独立客户端；关键写入经“候选—确认”流程，降低 AI 误落地风险；开发环境所有端口仅绑定 127.0.0.1，可通过 docker compose 一键启动；材料、纪要与任务沿既有会议闭环组织，学习成本较低。

3.2 功能需求分析

年轮的业务闭环可概括为主链：认证 → 会议 → 材料上传解析 → RAG 检索 → 会前准备 → 会中记录与问答 → 纪要与行动项 → 个人任务 → 未解决问题。在此主链基础上，系统扩展了会议模板、按用途模型路由、个人知识库、记忆中心、本地工作区与音频处理，使闭环在“输入丰富度”和“输出可用性”两个方向上同时加强。

3.3 非功能需求分析

非功能需求直接约束了架构的“不可妥协项”。年轮从性能、易用性、可扩展性、兼容性四个维度提出非功能要求，并将数据隔离与安全作为贯穿性约束，每项需求都有可定位的实现证据。

表 3-1 非功能需求

| 类别 | 要求 | 实现证据 |
| --- | --- | --- |
| 性能 | 检索与生成响应可控，解析与向量化批量处理 | top_k=5、min_score=0.3；Embedding 批量 ≤16、单批超时 30 s；LLM 单次超时 60 s、最多 3 次尝试 |
| 易用性 | 关键写入经“候选—确认”，降低 AI 误落地；浏览器 B/S 形态 | 行动项、纪要、问题先产候选经确认落库；本地工作区镜像落盘；整理链三级回退，材料不完整仍可用 |
| 可扩展性 | 模型可替换、用途可路由，业务与 AI 分层 | LLM BYOK + ModelPurpose；OpenAI 兼容接口；AI 能力层横向服务业务服务；Retriever Protocol 抽象 |
| 兼容性 | 主流浏览器访问；常见文档与音频格式可解析 | Vue + Vite 响应式前端；材料 pdf / docx / txt；音频 mp3 / wav / m4a / webm；PostgreSQL 16 + pgvector |
| 安全与隔离 | 仅访问本人数据，密钥加密、URL 校验、口令哈希 | SQL 层按 user_id 过滤，越权返回 404；Fernet + SSRF 校验 + bcrypt |

该表按类别列出非功能要求及其可定位的实现证据。

3.4 约束、非目标与权限边界

约束：MVP 阶段不引入 refresh token；后端为单进程 uvicorn；前端运行 Vite 开发服务器；开发环境所有端口仅绑定 127.0.0.1。非目标：多租户组织协作、WebSocket/SSE 流式转写、实时语音对话、移动端原生应用。

权限模型以用户数据隔离为硬边界：业务查询在 SQL 层按 user_id 过滤，越权统一返回 404，而非 403，以避免资源存在性探测。资源归属链为 users → meetings → {materials, records, audio, minutes, action_items, issues}，知识库与记忆直接归属 user_id。归档会议为只读状态；已确认音频、已转换行动项不可删除。这些约束将直接反映在状态机设计与 SQL 过滤策略中。

第四章 系统设计

需求分析划定了年轮的能力边界与不可妥协项。本章在“单体后端 + 个人数据隔离”前提下，依次给出总体架构、业务模块、数据库表与详细设计，把 AI 能力安全、可测试地组织进来。

4.1 架构设计

系统为前后端分离的单体后端架构。前端只负责展示、交互与 API 调用，不直接访问数据库，也不持有任何模型密钥；后端路由层只处理 HTTP 请求、依赖注入与响应，业务规则下沉到服务层，查询与持久化收敛在仓储层；AI 能力层（LLM、Embedding、RAG、解析、转写）不写入会议 CRUD，业务服务通过 build_llm_client / build_embedding_client / TranscriptionClient 调用 AI 能力，形成“业务与 AI 分层隔离”的结构。

如图 4-1 所示，年轮分层架构的核心特征是前端、API、业务服务、AI 能力与数据层之间职责单一，AI 能力层横向服务于多个业务服务而不反向侵入业务规则。

图 4-1 OpenMIND 分层架构

该图自上而下展示前端、API、业务服务、AI 能力与数据层的分层职责，以及 AI 能力层对外部模型服务的横向调用关系。

表 4-1 分层职责与边界

| 层 | 目录 | 职责 | 边界 |
| --- | --- | --- | --- |
| 前端 | frontend/src/ | 展示、交互、调用 API | 不直接访问数据库，不持有模型密钥 |
| 路由层 | backend/app/api/ | HTTP 请求、依赖注入、响应 | 不含业务规则 |
| 服务层 | backend/app/services/ | 业务规则、状态流转、权限 | 不直接写 HTTP |
| 仓储层 | backend/app/repositories/ | 查询与持久化 | 不含业务规则 |
| AI 能力层 | backend/app/ai/ | LLM / Embedding / RAG / 解析 / 转写 | 不写会议 CRUD |
| 数据层 | PostgreSQL + pgvector + storage/ | 持久化与文件 | — |

该表说明各层所在目录、承担职责与不得跨越的边界。

4.2 业务模块设计

后端按业务领域划分为 16 个路由模块，每个模块对应一组相关功能与一个后端路由文件；路由层只处理 HTTP 请求与依赖注入，业务规则下沉到服务层，查询与持久化收敛在仓储层。各功能模块与后端路由模块的对应关系如下表所示。

表 4-2 功能模块与后端路由模块

| 模块 | 功能 | 后端路由模块 |
| --- | --- | --- |
| 认证 | 注册、登录、当前用户 | auth |
| 会议 | 创建 / 查询 / 归档 | meetings |
| 材料 | 上传、解析、索引、删除 | materials |
| 记录 | 会中记录 CRUD | records |
| 会前准备 | 生成 / 确认准备稿 | preparations |
| 问答 | 带来源问答、整理链 | ai_chat |
| 纪要 | 生成 / 确认、模板 | minutes、templates |
| 行动项 | 提取 / 确认 / 转任务 | action_items |
| 任务 | 状态流转、归档 | tasks |
| 问题 | 提取 / 解决 / 取消 | issues |
| 知识库 | 文档上传 / 索引 / 检索 | knowledge |
| 记忆 | 读写用户记忆 | memory |
| 模型配置 | LLM BYOK、用途模型、模型清单 | settings |
| 音频 | 上传 / 分片边录边转 / 转写 / 确认 | audio |
| 健康 | 健康检查 | health |

该表把业务功能逐项对应到后端路由模块，便于按模块定位代码。

4.3 数据库表设计

系统共 16 张 ORM 表，按归属关系分为三组：会议主线表以 meetings 为中心，关联材料、记录、音频、纪要、行动项与问题；知识库与记忆表直接归属 user_id；模型配置表保存 BYOK 密文与用途模型。表名与业务用途如下表所示。

表 4-3 数据库表清单

| 表名 | 业务用途 |
| --- | --- |
| users | 用户账号、口令哈希与认证信息 |
| meetings | 会议主表，承载会议归属与归档状态 |
| meeting_materials | 会议上传材料（pdf / docx / txt） |
| document_chunks | 材料向量分块，供会议问答 RAG 检索 |
| meeting_records | 会中文字记录与问答记录 |
| preparations | 会前准备稿（draft → confirmed） |
| meeting_minutes | 会议纪要（draft → confirmed） |
| action_items | AI 候选行动项（pending_confirmation → confirmed / converted） |
| personal_tasks | 已确认转换的个人任务 |
| open_issues | 会议遗留未解决问题 |
| meeting_templates | 会议纪要模板（内置 6 种 + 自定义） |
| knowledge_documents | 个人知识库文档 |
| knowledge_chunks | 知识库向量分块，供知识库检索 |
| user_memories | 用户记忆，按用途注入 Prompt |
| user_model_configs | BYOK 模型配置，密钥以 Fernet 密文入库 |
| meeting_audio | 会议音频及分片转写 segments（JSONB） |

该表列出 16 张 ORM 表及其业务用途。

在表 4-3 的业务用途之外，数据库在主键归属、唯一约束与向量检索索引上遵循以下约定。

（1）主键与外键归属：各业务表以代理主键标识记录；外键沿资源归属链 users → meetings → {materials, records, audio, minutes, action_items, issues} 关联，知识库文档、知识库分块与用户记忆直接归属 user_id，模型配置归属用户。

（2）唯一约束：行动项以 action_id 唯一约束保证“确认—转任务”幂等，重复转换同一行动项被拦截，不产生重复任务；其余唯一性由业务状态与后端校验配合保障。

（3）向量列与检索索引：document_chunks 与 knowledge_chunks 保存 1024 维 embedding 向量列；当前阶段 RAG 先在 SQL 层按 user_id 与 scope 过滤候选分块，再在应用层计算余弦相似度排序，未启用 ANN 向量索引，HNSW 等向量索引列入后续规划。

（4）状态约束：会议、材料、音频、纪要、行动项、任务与问题的合法流转由后端 _ALLOWED_TRANSITIONS 硬约束，非法流转返回 409；数据库表结构本身不表达状态机规则。

4.4 详细设计

为便于评审复现，年轮的模块统计采用明确的排除规则。API Router 共 16 个（api/v1/ 排除 __init__.py 与 router.py，含 health）；HTTP 路由装饰器 76 个（GET 25 / POST 30 / PATCH 9 / PUT 3 / DELETE 9），加上 main.py 的 GET /health 合计 77 个；ORM 表 16 个；Alembic 迁移 22 个，head 为 0022_audio_segments；services 与 repositories 各 16 个（排除 __init__.py）。

上述口径与后端分层一一对应：api 目录对应路由模块，services 与 repositories 各承载业务规则与查询持久化，ai 目录承载 AI 能力封装；排除 __init__.py 与聚合入口 router.py，是为避免把初始化代码和路由汇总文件误计为业务模块。各项规模指标在附录 A 中给出可复现的统计口径，便于评审对照源码逐项核对。

年轮最具架构代表性的数据流是会议问答的 RAG 流程。其核心设计不是“先向量检索再过滤”，而是 SQL 先按 user_id 与 scope 过滤候选分块，再在应用层计算余弦相似度。检索范围按 scope 分为三类：

（1）current_meeting：叠加 meeting_id，仅检索当前会议材料；材料经 document_chunks → meeting_materials → meetings 过滤 meetings.user_id，并叠加 meeting_materials.meeting_id。

（2）current_and_history：仅按 user_id 过滤，不限定单次会议，在当前会议材料基础上叠加本人全部历史会议材料。

（3）knowledge_base：检索个人知识库；经 knowledge_chunks → knowledge_documents 过滤 knowledge_documents.user_id。

两条检索泳道在应用层按余弦相似度排序，经 top_k=5、min_score=0.3 筛选后，与会议记录（不入向量索引，最近 ≤20 条 / 8000 字作为直接上下文）和用户记忆共同组装 Prompt，调用 LLM 生成带 sources 的回答。无片段且无记录时返回“证据不足”，不编造答案。

如图 4-2 所示，会议问答从用户问题、scope 分流、SQL 权限下推、Query Embedding、应用层余弦排序、Top-K 筛选到 Prompt 组装与 LLM 调用的完整链路，虚线表示 scope 分支与证据不足分支。

图 4-2 会议问答 RAG 数据流

该图展示用户问题经 scope 分流、SQL 权限下推、向量编码、余弦排序、Top-K 筛选到 Prompt 组装与 LLM 回答的完整 RAG 链路。

这一数据流的关键收益在于：越权分块在 SQL 层就被排除，不会进入应用层内存；会议材料与个人知识库通过 scope 参数隔离，临时材料不会污染长期知识库；来源可回溯，回答可附带分块与来源会议/文档标识。规模化代价是候选集仍需全表拉取后在应用层排序，ANN 索引（HNSW）被列入后续规划，而非当前阶段的必要复杂度。

年轮对关键实体采用显式状态机约束，避免 AI 输出或前端操作绕过业务规则。会议只有 scheduled → archived，归档后写操作返回 409；材料为 uploaded → processing → processed / failed，失败无重试端点，需重新上传；音频为 uploaded → processing → transcribed / failed → confirmed，confirmed 要求存在转写文本，failed 可经 retry 重新进入 processing；纪要/准备稿为 draft → confirmed，必须经用户确认；行动项为 pending_confirmation → confirmed → converted，仅已确认可转任务，已转换不可删除；任务为 todo → in_progress → completed，todo/in_progress 可取消，非法流转由后端 _ALLOWED_TRANSITIONS 硬约束返回 409；问题为 open → resolved / cancelled。

表 4-4 核心实体状态流转与约束

| 实体 | 状态流转 | 关键约束 |
| --- | --- | --- |
| 会议 | scheduled → archived | 归档后写操作 409 |
| 材料 | uploaded → processing → processed / failed | 失败需重新上传，无重试端点 |
| 音频 | uploaded → processing → transcribed / failed → confirmed | confirmed 需有转写文本；failed 可 retry |
| 纪要 / 准备稿 | draft → confirmed | 经用户确认后生效 |
| 行动项 | pending_confirmation → confirmed → converted | 仅已确认可转任务；已转换不可删除 |
| 任务 | todo → in_progress → completed；todo/in_progress → cancelled | 非法流转 409 |
| 问题 | open → resolved / cancelled | 转换表约束 |

该表汇总关键实体的合法状态流转路径与后端硬约束。

从架构视角看，状态机是“AI 候选—用户确认—业务落地”原则的代码化：AI 不直接创建任务，不直接确认纪要，所有关键写入都经过显式状态流转与后端复核。

本节为安全设计要点；需求层面的约束、非目标与隔离边界见 3.4，BYOK 与密钥轮换的实现细节见 6.4。设计层面包括：

（1）认证授权：注册与登录经 bcrypt 校验口令。

（2）令牌策略：登录后签发 HS256 访问令牌（默认 1440 分钟过期），MVP 阶段不引入 refresh token。

（3）受保护接口：由依赖注入解析当前用户。

（4）请求体校验：请求体由 Pydantic 校验。

（5）状态流转校验：关键状态流转由 _ALLOWED_TRANSITIONS 硬约束，非法流转返回 409。

（6）上传校验：上传文件类型与大小受 MAX_UPLOAD_MB 约束（默认 20 MB），详见 5.1。

4.5 接口设计

后端接口遵循 RESTful 风格，以资源名词表示业务对象，用 HTTP 动词语义区分查询、创建、更新与删除操作；业务接口统一挂载于 /api/v1 前缀之下，各模块端点清单汇总见附录 B。

（1）鉴权与隔离：受保护接口由依赖注入解析当前登录用户，业务查询在 SQL 层按 user_id 过滤，越权访问统一返回 404，不泄露资源是否存在。

（2）请求与响应：请求体由 Pydantic 校验，非法请求在进入业务逻辑前被拦截；正常响应以 JSON 返回对应资源或操作结果，错误情形返回对应错误码与 HTTP 状态。

（3）错误码约定：外部依赖与业务故障被编码为显式错误码，并区分可重试与不可重试，具体错误码、触发条件与重试策略见 6.2 表 6-2；状态流转非法、资源不存在等业务错误由服务层与状态机统一返回。

（4）模块对应：各接口按 4.2 表 4-2 的业务模块归入对应路由文件，路径与模块职责保持对应，便于按模块定位代码。

第五章 核心功能实现

系统架构划定了业务闭环的组织方式，本章展示这些能力如何被落地为可验证的业务闭环。年轮的核心功能不是孤立接口的集合，而是“状态机 + 权限校验 + AI 候选 + 用户确认”在每条业务线上的具体落地。以下选取会议材料、会前准备与问答、纪要与行动项任务、音频边录边转、本地工作区五条主线展开。

5.1 会议管理与材料解析

会议管理提供创建、查询与归档；归档后写操作由 meeting_service 返回 409。材料上传支持 pdf / docx / txt，单文件 ≤20 MB（MAX_UPLOAD_MB），流程为 uploaded → processing → processed / failed：解析后按句子边界切分（800 字 / overlap 120），经 Embedding 批量 ≤16 向量化后写入 document_chunks。材料解析失败置 failed 且不提供重试端点，使失败状态可观测，但要求用户重新上传。数据模型上，meetings(status)、meeting_materials(processing_status, parse_error)、document_chunks(embedding) 共同支撑材料从上传到可检索的完整链路。

5.2 会前准备与会议问答

会前准备由材料与用户记忆生成准备稿，状态为 draft → confirmed，确认后生效。会议问答的核心是 scope 选择：current_meeting（当前会议材料）、current_and_history（在当前会议材料基础上叠加本人全部历史会议材料）或 knowledge_base（个人知识库）。检索结果与会议记录、用户记忆组装后调用 LLM，返回 answer + sources；无证据时拒答。整理链支持 organize / summary / brief / polish，其中 summary / polish 要求严格 JSON；_resolve_organize_transcripts 采用三级回退：text > audio > record > 最近记录，保证整理链在材料不完整时仍可工作。记录不进入向量索引，而是以最近 ≤20 条 / 8000 字作为直接上下文注入，避免索引噪声并保留近期对话的完整性。

5.3 纪要与行动项—任务闭环

纪要按照模板生成，状态为 draft → confirmed，模板内置 6 种并支持自定义（docx / txt / md，内容 ≤20000 字），支持分类与纯文本模板。行动项的完整闭环为：从记录中提取候选（pending_confirmation）→ 用户确认（confirmed）→ 显式转任务（converted）。action_id 唯一保证转任务幂等，已转换行动项不可删除；task_service 的 _ALLOWED_TRANSITIONS 对任务状态流转做硬约束，非法流转返回 409。这条链路是年轮“AI 只产候选、不经确认不落地”原则最集中的体现。

5.4 音频处理与分片边录边转

音频处理分为整段上传转写与分片边录边转两条路径。整段上传支持 mp3 / wav / m4a / webm（≤20 MB），同步转写后返回 transcript 与分段，状态为 uploaded → processing → transcribed / failed，retry 可重试，已确认不可重试。分片边录边转流程如下：

（1）live/start 建立 processing 会话；

（2）live/chunk 按 seq 连续上传分片（offset_seconds 为相对时间）；

（3）逐片 ASR，成功追加 segment 并重建全文；

（4）单片失败仅记录 error，不中断会话；

（5）会话内 segments/{seq}/retry 可单片重试；

（6）live/finish 按序合并为主文件并清理临时分片，全文非空置 transcribed，否则 failed；

（7）segments/marker 标记重点 / 决议 / 疑问，PATCH /audio/{id} 按行重拆分段；

（8）confirm 生成 RecordType.transcript 会议记录并置 confirmed（幂等），已确认（有 record_id）不可删除。

如图 5-1 所示，分片边录边转从建立会话、上传分片、逐片 ASR、追加分段、失败重试、结束合并、标记编辑到确认生成会议记录的完整流程。

图 5-1 音频分片边录边转流程

该图展示分片边录边转从建立会话、逐片上传转写、失败重试到确认生成会议记录的步骤与分支。

分片存储于 audio/{id}/chunks/，结束后合并清理；meeting_audio(segments JSONB) 保存 seq / offset_seconds / text / marker_type / error。需要明确边界：这是分块上传 + 逐片转写，不是 WebSocket / SSE 流式；真实 FunASR 已跑通转写 → 确认 → 生成记录，外部 ASR 未验证，浏览器麦克风录音未验收。

5.5 本地会议工作区

本地工作区使用 File System Access API（showDirectoryPicker + requestPermission），目录句柄存入 IndexedDB，写入由前端发起，未授权时静默跳过；自动化仅验证浏览器不支持时的降级提示，真实目录授权、写入与重开未验收。

工作区定位为前端侧的本地镜像落盘，与后端 storage 目录分工：后端 storage 保存服务端处理所需的会议材料、音频与模板文件，本地工作区则把用户确认后的资料、纪要与录音按目录结构镜像到浏览器授权的本地文件夹，供离线查阅。镜像目录按「OpenMIND / 会议分类 / 会议标题 / 资料、纪要、录音」组织，目录句柄在会话间持久化，权限过期可一键重新授权；未连接或写入失败时返回跳过或失败状态，不阻断会议主流程。

5.6 个人知识库与用户记忆

个人知识库支持文档上传、解析、索引与语义检索，与会议材料通过 scope 隔离。

用户记忆手动维护并按用途注入：preparation 注入角色 / 场景 / 风格，chat 与 minutes 注入表达偏好，minutes 额外注入模板偏好。

知识库与记忆共同构成会议之外的长期上下文：知识库沉淀可检索的文档材料，记忆沉淀用户的稳定偏好与背景；二者均按 user_id 归属，不进入他人会话。与会议材料的区别在于，知识库文档可被 scope=knowledge_base 检索，而记忆按用途在 Prompt 组装时定向注入，不参与向量相似度排序。

5.7 模型配置

模型配置支持 LLM BYOK、用途模型、模型清单与删除，Embedding 服务端统一、用户不可自备，记忆不自动提取。

模型配置面向用户设置入口：用户可填写 LLM 的 api_base、api_key 与 model，按准备、问答、纪要、提取等用途分别指定模型，并从服务商模型清单中选择，配置也可整体清空。Embedding 模型由服务端统一配置，用户侧不提供自备入口。本节描述功能入口与配置边界，LLM 客户端封装、密钥加密治理与探测容错的集成细节见第六章。

第六章 AI 技术方案

核心功能确定了业务对 AI 的调用需求，本章进一步回答“为什么选这些 AI 技术、如何集成、如何优化”。年轮的 AI 方案有一条贯穿始终的原则：AI 输出是候选，不是事实；外部依赖可失败，业务不可被拖垮；密钥与数据边界必须可审计。

6.1 选型理由：AI 技术选型比较

年轮在 LLM、Embedding、RAG、ASR、结构化输出与模型配置六个能力点上做了明确的取舍，优先保障“供应商可替换、权限不下推给模型、失败可判别、成本可归属”。

表 6-1 AI 技术选型比较

| 能力 | 采用方案 | 选择理由与收益 | 代价与限制 |
| --- | --- | --- | --- |
| LLM | OpenAI 兼容，统一 LLMClient | 事实标准、供应商可替换、客户端统一 | 依赖上游稳定性；同步非流式 |
| Embedding | 服务端统一 OpenAI 兼容 /embeddings | 维度一致、密钥集中、与 LLM 解耦 | 用户不可自备，依赖服务端配置 |
| RAG | SQL 权限下推 + 应用层余弦 | 越权数据不入应用层，纯 Python 可测 | 全表拉取，规模化代价高；ANN 为规划项 |
| ASR | 外部兼容 ASR + 本地 FunASR | 本地不出网 / 外部免算力 | 均非流式；分片边录边转补偿 |
| 结构化输出 | JSON + Pydantic | 格式错误可判别 | 不保证事实正确 |
| 模型配置 | LLM BYOK + 用途/请求级模型名覆盖 | 成本边界清晰、按用途选型 | 密文入平台库；Embedding 不可自备 |

该表比较各 AI 能力点的采用方案、收益与代价限制。

6.2 集成方式：LLM 调用、错误码与重试降级

LLMClient 统一封装 chat / chat_json / probe / list_models，默认 temperature=0.2、单次超时 60 s、最多 3 次尝试、退避 1 s / 3 s。配置解析由 resolve_model_config 完成：LLM 取用户配置（Fernet 解密），仅当 ALLOW_GLOBAL_FALLBACK=true 时，未配置字段才回退全局；用途模型（preparation / chat / minutes / extraction）与请求级 model_override 只覆盖模型名，不改变 api_base / api_key；Embedding 始终取服务端配置。保存前对 LLM 执行 probe() 连通性校验，遇 429 视为密钥有效放行并返回 llm_probe_verified=false，避免限流被误判为密钥失效；服务商 GET /models 拉取模型清单供选择。

外部依赖的失败模式被显式编码为错误码，并区分“可重试”与“不可重试”，避免盲目重试放大故障或掩盖配置错误。

表 6-2 外部依赖错误码与重试策略

| 故障 | 错误码 | 行为 |
| --- | --- | --- |
| 超时 | MODEL_TIMEOUT(504) | 可重试，最多 3 次 |
| 限流 | RATE_LIMITED(429) | 可重试；保存探测遇 429 视为密钥有效放行 |
| 上游 | INTERNAL_ERROR(500) | 可重试，受控 500 |
| 密钥无效 | MODEL_CONFIG_INVALID(400) | 不重试 |
| 额度不足 | MODEL_QUOTA_EXCEEDED(402) | 不重试 |
| 未配置 | MODEL_CONFIG_REQUIRED(400) | 网络调用前返回 |
| 输出非法 | MODEL_OUTPUT_INVALID(502) | 不重试 |

该表列出外部依赖故障对应的错误码及是否可重试。

6.3 集成方式：Embedding 与 RAG 检索

Embedding 维度固定为 1024，批量 ≤16，单批超时 30 s，3 次尝试，维度不符即报错以保证索引一致性。RAG 采用“SQL 先过滤、应用层再算余弦”：先按 user_id 与 scope 限定候选分块，再计算 query 与分块的余弦相似度并排序，top_k=5、min_score=0.3。切分粒度为 800 字、重叠 120 字，按句子边界切分，避免语义截断。会议记录不进入向量索引，而是作为直接上下文注入（最近 ≤20 条 / 8000 字）；用户记忆通过 memory_context_for(..., "chat") 按用途注入。大模型输出与检索均为同步调用，在 MVP 阶段以可测试性优先于流式体验。

6.4 集成方式：BYOK 与密钥治理

LLM 密钥以 Fernet 密文存入平台库，加密密钥由 SECRET_KEY 经 SHA-256 派生，支持 SECRET_KEY_PREVIOUS 轮换兼容，接口仅回传掩码。api_base 保存时执行 SSRF 校验（默认仅公网 HTTPS，ALLOW_PRIVATE_MODEL_ENDPOINTS 可放开）并实测探测。Embedding 不支持用户自备，由服务端统一配置。ALLOW_GLOBAL_FALLBACK 默认为 false，且只作用于 LLM，不改变 Embedding 的服务端统一来源。BYOK 解决的是“用谁的密钥”，不改变“请求经后端转发”的数据路径；云端 LLM / Embedding 与外部 ASR 仍会产生数据出网，本地 FunASR 路径不出网。

6.5 集成方式：Prompt 与结构化输出

Prompt 集中于 ai/prompts/，按用途拆分：chat / prepare / minutes / extract_*，以及整理链 organize（整理任务枚举 OrganizeTask：organize / summary / brief / polish）。chat_json 使用 Pydantic 校验；整理链的 summary / polish 要求严格 JSON，_parse_structured 对代码块与首尾括号做容错剥离后重试。结构化输出只约束格式，不保证事实正确，因此年轮统一采用 “候选—确认”分离：行动项、问题、纪要均先产候选，经用户确认后才落库或转任务。

6.6 优化策略

年轮的 AI 优化围绕不越权、不混检、结构稳定、失败可解释、成本可归属五个目标展开，具体策略如下：

（1）RAG 检索优化：SQL 权限下推与 scope 隔离，使越权分块不进入应用层，材料不污染知识库。

（2）上下文优化：top_k=5 / min_score=0.3 / chunk 800 + overlap 120 平衡召回与噪声，并以最近记录补足近期上下文。

（3）Prompt 优化：按用途拆分并注入记忆与模板，减少指令冲突。

（4）输出可靠性：JSON + Pydantic 校验与“候选—确认”机制，AI 不直接建任务，action_id 唯一防重复。

（5）调用稳定性：分级重试、超时与 429 容错保障。

（6）成本控制：BYOK、默认关闭全局回退与 Embedding 服务端统一配置，成本由密钥持有方承担，密钥不明文返回。

第七章 测试与部署

系统与功能的可验证状态需要以可复现的测试证据来支撑。年轮的测试策略刻意区分 Mock 测试与真实供应商测试，二者分开统计、互不替代：Mock 覆盖异常路径与边界，真实服务验证外部依赖可用性，PostgreSQL 集成验证隔离与持久化，Playwright E2E 验证浏览器端主链路与后端状态一致性。

7.1 测试环境与策略

代码基线为 main @ 8953907（2026-11-04），下列测试结果基于该基线执行。测试分四类环境：

（1）容器单元/接口测试：后端 Python 3.13.16 + pytest + SQLite 内存库并 monkeypatch Embedding，命令 python -m pytest；前端 Node v22.23.2 / Vitest 2.1.9，命令 npm run test。

（2）隔离测试栈：后端 8010、前端 5174、测试库 db-test 55432、Mock AI 9000；PostgreSQL 16.15 + pgvector 0.8.7 为该栈实测版本，本地 OpenAI 兼容 Mock LLM/Embedding/ASR，编排见 tests/compose.test.yml 与 tests/README.md。

（3）真实服务验证：GLM-4-Flash 云模型、本地 FunASR 转写。

（4）浏览器端到端：Playwright 1.64.1 + Microsoft Edge，命令 npx playwright test。

7.2 测试结果与关键用例

表 7-1 自动化测试执行结果

| 类别 | 检查项 | 结果 |
| --- | --- | --- |
| 单元 / 接口 | 后端 pytest | 350 collected / 350 passed / 0 failed / 0 skipped / 0 errors；98.94 s |
| 静态检查 | 后端 ruff | All checks passed |
| 单元 / 组件 | 前端 Vitest | 87 files / 449 passed；连续 5 次全量通过 |
| 质量门禁 | typecheck / lint / build | 全部通过 |
| 真实数据库 | PostgreSQL 集成 | 13/13；ORM 16/16；重启持久性通过 |
| Mock HTTP | AI 全链路 | 22/22 |
| Mock HTTP | 音频全流程 | 17/17 |
| 安全 | 越权 / 密钥 / 上传 / 状态机 | 14/14 |
| 配置级 | SSRF | 6/6 |
| 配置级 | Fallback 默认关闭 | 4/4 |
| 浏览器 E2E | Playwright | 8 spec / 8 case；连续 3 轮通过（55.7 / 52.3 / 59.9 s） |

该表汇总各测试类别的检查项与执行结果。

真实服务方面，GLM-4-Flash 完成 2 次真实供应商调用且均成功；本地 FunASR 完成音频转写 → 转写确认 → 生成会议记录全流程。真实调用用于确认外部依赖可用性，异常路径与边界仍由 Mock 覆盖。

为便于评审直观理解“测了什么、断言了什么”，下表按业务主线列出代表性用例与验证点。E2E 的关键断言直接核对后端状态，而非仅检查按钮或提示。

表 7-2 关键测试用例与验证点

| 用例编号 | 测试层级 | 业务场景 | 关键操作 | 预期结果 / 断言 |
| --- | --- | --- | --- | --- |
| TC-01 | 后端单元 | 越权访问会议 | 用户 A 请求用户 B 的会议详情 | 返回 404，不泄露资源存在性 |
| TC-02 | 后端单元 | 材料解析失败 | 上传不可解析文件 | 状态置 failed，parse_error 可观测 |
| TC-03 | AI Mock | RAG 来源隔离 | 当前会议 scope 问答 | sources 仅含当前会议材料分块，不含知识库分块 |
| TC-04 | AI Mock | 无证据拒答 | 空会议 + 空知识库提问 | 返回“证据不足”，不调用 LLM 编造 |
| TC-05 | AI Mock | 429 探测容错 | LLM probe 返回 429 | 放行，llm_probe_verified=false |
| TC-06 | AI Mock | BYOK 密钥掩码 | 保存后再 GET 配置 | 密钥仅回传掩码，明文不泄漏 |
| TC-07 | PostgreSQL 集成 | 用户数据隔离 | 跨用户查询材料 / 记录 / 任务 | SQL 过滤后为空，越权 404 |
| TC-08 | PostgreSQL 集成 | action_id 唯一约束 | 重复转换同一行动项 | 第二次转换被幂等拦截，不产生重复任务 |
| TC-09 | 音频 Mock | 单片失败不中断 | live/chunk 某片 ASR 失败 | 会话继续，该片记录 error，其余分段成功 |
| TC-10 | 音频 Mock | 分片重试 | 对失败 seq 调用 retry | 该片重新转写并合并，全文完整 |
| TC-11 | 安全 | SSRF 拦截 | 保存私网 api_base | 默认拒绝；放开开关后可保存 |
| TC-12 | E2E task-closure | 行动项 → 任务闭环 | 确认行动项 → 转任务 → 更新状态 → 刷新 → GET /tasks/{task_id} | 刷新后后端返回 status=in_progress |
| TC-13 | E2E minutes-flow | 纪要确认持久化 | 生成草稿 → 确认 → 刷新 → GET /meetings/{id}/minutes | status=confirmed，内容持久化 |
| TC-14 | E2E audio-flow | 音频确认生成记录 | 上传 → 转写 → 确认 → GET /meetings/{id}/records | 存在 transcript 类型记录 |
| TC-15 | E2E ai-flow | 带来源问答 | 生成准备稿 → 提问 → 生成纪要 → 提取行动项 | 回答带 sources，准备稿/纪要/行动项均产出 |

该表按业务主线列出代表性用例、关键操作与断言。

E2E 共 8 个 spec / 8 个 case，覆盖 core-flow、ai-flow、audio-flow、model-settings、local-workspace、auth-flow、minutes-flow、task-closure；连续 3 轮 8/8 通过，0 failed、0 skipped，未使用 test.skip、test.fixme、固定 sleep 或空断言。

7.3 部署拓扑与边界

开发环境通过 docker compose -f docker/compose.dev.yml 启动 db / backend / frontend（可选 --profile asr），所有端口绑定 127.0.0.1：db 5432（PostgreSQL 16 + pgvector，数据卷持久化）、backend 8000（FastAPI 单进程 uvicorn）、frontend 5173（Vite 开发服务器）、asr 10096（本地 FunASR，可选）。关键环境变量包括 DATABASE_URL、SECRET_KEY / SECRET_KEY_PREVIOUS、LLM_API_BASE/KEY/MODEL、EMBEDDING_API_BASE/KEY/MODEL/DIM、ASR_API_BASE/KEY/MODEL、ALLOW_GLOBAL_FALLBACK（默认 false）、ALLOW_PRIVATE_MODEL_ENDPOINTS（默认 false）、STORAGE_DIR（容器内默认 /storage，宿主挂载 ../storage）。

快速启动：在仓库根目录执行 docker compose -f docker/compose.dev.yml up（可选追加 --profile asr 启动本地 FunASR）；后端也可在 backend/ 目录直跑 uvicorn app.main:app --host 127.0.0.1 --port 8000，前端在 frontend/ 目录执行 npm run dev。环境变量样例见 docker/.env.example，复制为 docker/.env 后按注释填写。后端目录结构为 backend/app/ 下 api（路由）、services（业务规则）、repositories（查询持久化）、ai（AI 能力）、core（安全/配置/校验）、models 与 schemas（数据模型）；持久化卷为 pgdata 与本地 storage（compose 内挂载 ../storage:/storage）。

如图 7-1 所示，开发环境部署拓扑：浏览器 → Vite 前端 → FastAPI 后端 → PostgreSQL + pgvector / 本地 storage；后端按需调用外部 LLM / Embedding / ASR 或本地 FunASR。

图 7-1 开发环境部署拓扑

该图展示开发环境中浏览器、前端、后端、数据库与本地存储的部署位置、端口，以及后端对外部与本地 AI 服务的调用关系。

第八章 创新点与项目技术亮点

核心功能的落地方式中已经蕴含了若干具有辨识度的设计选择。本章将这些创新点从实现细节中提炼出来，按“技术 + 应用”两个层面归纳，并给出每个创新点的问题、机制与验证状态。年轮的创新不在于引入某一种新模型，而在于在个人数据隔离的强约束下，把 RAG、BYOK、状态机与音频工作流组合成可测试、可审计的工程闭环。

8.1 技术创新点

（1）双来源权限下推 RAG。传统 RAG 常见做法是先向量检索再过滤，越权分块可能进入应用层，临时材料也可能污染长期知识库。年轮的机制是 SQL 先按 user_id 过滤，材料经 meetings.user_id（当前会议再叠加 meeting_id），知识库经 knowledge_documents.user_id，再在应用层做余弦排序，并通过 scope 区分 current_meeting / current_and_history / knowledge_base。价值在于越权数据在 SQL 层被排除，材料与知识库互不污染，来源可回溯。验证方面，AI Mock 22/22、PostgreSQL 集成 13/13、E2E 问答来源均已覆盖。

（2）LLM BYOK 与模型调用安全边界。Token 成本、密钥泄漏与模型地址 SSRF 是 BYOK 场景的典型风险。年轮以 Fernet 密文入库、仅返回掩码，SECRET_KEY 经 SHA-256 派生并支持 SECRET_KEY_PREVIOUS 轮换，保存/探测时做 SSRF 校验，默认关闭全局回退，429 放行并标记 llm_probe_verified=false。边界是密文仍存平台库，非硬件隔离，Embedding 仍服务端统一，BYOK 不改变请求经后端转发。

（3）行动项“候选—确认—转任务”机制。AI 直接建任务会带来误落地、重复任务与状态跳过风险。年轮让 AI 只产候选（pending_confirmation），确认后 confirmed，显式转任务 converted；action_id 唯一保证幂等，后端 _ALLOWED_TRANSITIONS 约束状态。E2E task-closure 覆盖确认 → 转任务 → 状态更新 → 刷新后后端复核，单元测试覆盖非法流转。

（4）分片音频上传、逐片转写与确认生成记录。长音频等待久、单片失败需整段重来、转写与记录缺少追溯，是会议音频的常见痛点。年轮以 live/start 建会话、live/chunk 按 seq 上传并逐片转写，成功追加分段，失败记录 error 不中断，segments/{seq}/retry 单片重试，live/finish 合并清理，编辑后 confirm 生成 RecordType.transcript。音频 Mock 17/17、E2E audio-flow、真实 FunASR 流程均已覆盖；明确边界是分片上传非 WebSocket/SSE 流式。

（5）协议抽象与 Mock 测试。无真实模型/数据库时 AI 链路难测。年轮通过 httpx.MockTransport 注入传输层、Retriever Protocol 抽象检索器，使错误码、重试、结构化输出可重复测试；后端 pytest 350 项中包含相关 Mock 用例。

（6）模型探测的 429 容错：429 视为密钥有效放行并标记 llm_probe_verified=false，避免限流误判为密钥无效而阻塞配置保存。

8.2 应用创新点

应用层面的创新集中在“个人会议全流程可追溯”与“检索范围可控”，具体如下：

（1）会前中后闭环：准备稿 → 记录/问答 → 纪要 → 行动项 → 任务 → 问题收尾，所有实体以会议归属。

（2）scope 隔离检索：材料与知识库分 scope 检索，临时材料不污染长期知识。

（3）确认转任务幂等：行动项确认后转任务，以 action_id 唯一保证幂等。

（4）记忆按用途注入：preparation 获得角色/场景/风格，chat 与 minutes 获得表达偏好，minutes 额外获得模板偏好。

（5）分片边录边转：现场产出可编辑文本，单片失败可重试。

（6）本地工作区：通过 File System Access API 让文件可由用户自行落盘，代码已实现目录选择/授权/写入调用，E2E 仅验证不支持时的降级。

第九章 总结与展望

测试与部署展示了年轮当前的可验证状态与边界。在此基础上，本章总结完成情况与核心能力指标，并给出下一阶段的演进路线。年轮当前阶段的价值不在于“功能数量”，而在于在一个可测试、可复现的工程闭环中，把个人会议 AI 的关键风险点（越权、混检、AI 误落地、密钥泄漏、外部依赖不稳定）逐一收敛为可验证的机制。

9.1 完成情况

截至当前版本，年轮已覆盖从认证、会议、材料、检索到准备、记录问答、纪要、行动项、任务与问题的个人会议闭环，并配套模板、知识库、记忆、本地工作区与音频处理能力。下表从模块规模、自动化测试、真实数据库集成、Mock 全链路、安全配置校验与浏览器端到端等维度汇总可复现的成果指标，作为后续演进的基线。

表 9-1 成果指标

| 指标 | 数值 |
| --- | --- |
| 后端 Router / HTTP 路由 | 16 / 77 |
| ORM 表 / 迁移 | 16 / 22（head 0022_audio_segments） |
| 后端测试 | 350 项通过 |
| 前端测试 | 449 项，连续 5 次全量通过 |
| 前端质量门禁 | typecheck / lint / build 通过 |
| 真实 PostgreSQL 集成 | 13/13，ORM 16/16，重启持久性通过 |
| AI / 音频 / 安全 / SSRF / Fallback | 22/22、17/17、14/14、6/6、4/4 |
| 浏览器 E2E | 8 spec / 8 case，连续 3 轮通过 |
| 真实服务 | GLM-4-Flash 2 次调用成功；FunASR 转写 → 确认 → 生成记录成功 |
| 核心闭环 | 认证 → 会议 → 材料 → RAG → 准备 → 记录/问答 → 纪要/行动项 → 任务 → 问题，及模板、知识库、记忆、工作区、音频 |

该表汇总当前阶段的模块、测试与真实服务等核心成果指标。

9.2 未来规划

下一阶段按生产化、质量与体验、本地化与私有化三个方向递进：短期优先补齐部署与运维所需的工程能力，中期提升检索质量与交互体验，长期探索本地模型与私有化部署。各阶段目标如下表所示。

表 9-2 下一阶段路线

| 阶段 | 目标 |
| --- | --- |
| 短期 | 生产化部署（TLS / Nginx / 多 worker / 静态托管）、监控备份、应用层限流、异步任务、HNSW 索引 |
| 中期 | RAG 评测集与质量迭代、流式输出、检索重排序、扫描件 OCR |
| 长期 | 本地大模型替代、私有化一体机、企业知识库与多租户 |

该表按短期、中期、长期列出下一阶段的演进目标。

年轮当前的核心竞争力可概括为五个关键词：个人数据隔离、SQL 权限下推 RAG、BYOK + 密钥治理、候选—确认—转任务、分片边录边转。这些机制共同构成一个可演示、可复现、可审计的个人会议 AI 工程闭环，并为下一阶段生产化与规模化预留了演进接口。

附录 A 统计口径

本附录集中说明第 4.4 节与第 9.1 节采用的统计口径，便于复现核对。

（1）API Router 共 16 个：backend/app/api/v1/ 排除 __init__.py 与 router.py，含 health。

（2）HTTP 路由装饰器 76 个（GET 25 / POST 30 / PATCH 9 / PUT 3 / DELETE 9），加上 main.py 的 GET /health 合计 77 个。

（3）ORM 表 16 个；Alembic 迁移 22 个，head 为 0022_audio_segments；services 与 repositories 各 16 个（排除 __init__.py）。

（4）测试统计：后端 pytest 350 项；前端 Vitest 87 文件 / 449 通过；Playwright E2E 8 spec / 8 case。

附录 B API 模块与端点

API 共 16 个路由模块，合计 77 个 HTTP 端点（含 main.py 的 GET /health）。各模块业务职责如下。

表 B-1 API 模块与端点

| 路由模块 | 业务职责 |
| --- | --- |
| auth | 注册、登录与当前用户 |
| meetings | 会议创建、查询与归档 |
| materials | 材料上传、解析、删除与下载 |
| records | 会中文字记录与问答记录 |
| preparations | 准备稿生成、确认与查询 |
| ai_chat | 会议问答与 scope 检索 |
| minutes | 纪要生成、确认与模板套用 |
| action_items | 行动项候选提取、确认与转任务 |
| tasks | 个人任务查询与状态更新 |
| issues | 未解决问题登记与关闭 |
| knowledge | 个人知识库文档上传、索引与检索 |
| memory | 用户记忆维护与读取 |
| settings | 模型配置、模型清单与删除 |
| templates | 会议模板增删查与内置模板 |
| audio | 音频上传、分片边录边转与确认 |
| health | 服务健康检查 |

该表列出 16 个路由模块及其业务职责。

附录 C 测试执行记录与日志位置

测试结果汇总见 7.2 表 7-1，代表性用例与断言见 7.2 表 7-2。

原始执行日志位于仓库 docs/test-review/logs/：backend-pytest.log、frontend-vitest.log、e2e-restored-final-1/2/3.log、pg-integration.log、security_checks.log、ssrf_checks.log 等；隔离测试栈编排见 tests/compose.test.yml，环境与命令说明见 tests/README.md。
