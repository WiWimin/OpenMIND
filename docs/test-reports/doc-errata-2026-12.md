# 参赛文档勘误清单（技术文档 2.2 / 作品介绍文档 2.1）

- 核对时间：2026-12-19
- 核对对象：`技术文档2.2.docx`、`OpenMIND-作品介绍文档2.1.docx`
- 代码基线：`5226ea3`（develop 顶端，与 `main` 合并提交 `e82bb6e` 同树）
- 核对方式：文档正文与代码/配置/迁移/测试实测逐项比对，命令见每条「依据」
- 使用方式：只改下面列出的位置，`D` 节内容已核对一致，**不要动**

## A. 技术文档 2.2 —— 必改

| # | 位置 | 原文 | 应改为 | 依据 |
| --- | --- | --- | --- | --- |
| A1 | 1.4 代码规模 | 后端应用 17,917 行、后端测试 11,470 行、前端 27,177 行（按 c42e53f，非空行） | 后端应用 19,294 行、后端测试 11,567 行、前端 TS+Vue 30,706 行（按 5226ea3，非空行） | 按同一口径在 c42e53f 复算得 18,359 / 11,567 / 27,410，原数字复现不出；当前值用 `Get-ChildItem -Recurse -Include *.py,*.ts,*.vue` 统计非空行 |
| A2 | 1.4、6.2、表 6-1 | 后端 721 个 pytest 用例 | 736 个用例 | `def test_` 共 721 个，4 处 `parametrize` 展开后 pytest 收集 736 |
| A3 | 1.4、6.2、表 6-1 | 前端 508 个用例 | 531 个用例 / 93 个测试文件 | `npm run test -- --run`：93 passed；`it(` 计数 531 |
| A4 | 6.2 | 检索评测结果（作品介绍文档 1.7 版记录） | 作品介绍文档 2.1 版 3.7 节 | 数字本身无误：18 篇语料、36 正样本、16 负样本（8×2 scope）、Hit@5 0.972、MRR 0.944 |
| A5 | 4.4 | 候选行动项处于 waiting_confirmation 状态 | pending_confirmation | `backend/app/models/action_item.py`：pending_confirmation / confirmed / converted / cancelled |
| A6 | 5.4 | 已完成任务不能撤销 | completed 可退回 todo（撤销完成）；cancelled 才是终态 | `backend/app/services/task_service.py`：`_COMPLETED: {_TODO}`、`_CANCELLED: set()` |
| A7 | 5.2 | 内置 10 套模板，覆盖…六类文档，其中四套对应四类会议场景 | 10 套 = 6 套通用文档模板（会前摘要、会议议程、发言稿、会议纪要、会议记录、会议简报）+ 4 套场景模板（项目周会、需求评审、复盘、项目启动会）；分类字段为会前/会后/通用 | `backend/app/services/meeting_template_service.py` 的 `BUILTIN_TEMPLATES`、`_CATEGORIES` |
| A8 | 5.6 | 资料解析、向量索引、音频转写、纪要生成和批量导出 | job_type 仅 6 种：material_parse、knowledge_parse、audio_transcribe、minutes_generate、preparation_generate、agent_workflow；向量索引随解析任务完成，无批量导出任务 | `backend/app/api/v1/*.py` 中 `job_type=` 取值 |
| A9 | 5.7 | 统一使用 /api 前缀 | /api/v1 | `backend/app/core/config.py`：`api_v1_prefix = "/api/v1"` |
| A10 | 表 4-1 | 场景表 12 行，无 premise_check | 补一行：`premise_check｜chat｜0.0｜120｜20｜全局｜回答前前提核对` | `backend/app/ai/scenes.py` |
| A11 | 表 6-1 | 端到端 8 个核心业务用例；本地目录真实读写、跨浏览器兼容尚未覆盖 | 9 个 spec / 13 个 test；本地目录已有 10 步人工验收记录，并有 local-workspace.spec.ts 2 个用例 | `frontend/e2e/*.spec.ts`；`docs/test-reports/local-workspace-manual-acceptance.md` |
| A12 | 表 6-1 结果列 | 通过（待最终测试报告复核） | 通过（CI 与本地全量一致） | 本地 ruff / pytest / typecheck / lint / test / build 全绿，PR #73 CI 4 项 success |
| A13 | 6.4.1 | 系统提供 8 类能力开关 | 表 6-2 列出 8 组关键开关（配置中实际有 16 个 `*_enabled` 开关） | `backend/app/core/config.py` |
| A14 | 4.4 | 工作流进入 **waiting_confirmation** 状态后 | 应为 **waiting**（`agent_runs.status` 取值：pending / running / waiting / succeeded / failed / cancelled；`waiting_confirmation` 不是运行状态） | `backend/app/models/agent.py`、`backend/app/agent/workflow.py` |

## B. 技术文档 2.2 —— 建议统一

| # | 位置 | 原文 | 应改为 | 依据 |
| --- | --- | --- | --- | --- |
| B1 | 2.3、4.4 | 自研工作流引擎约 300 行 | 约 350 行 | `backend/app/agent/workflow.py` 353 行 |
| B2 | 表 1-1 | pgvector 0.8 | pgvector 扩展 0.8.x（实测 0.8.6；Python 客户端 pgvector>=0.3） | `docker exec openmind-db-1 psql -c "select extversion from pg_extension where extname='vector'"`；`backend/requirements.txt` |
| B3 | 6.2 | 测试基线为 commit c42e53f（2026-11-17） | 基线改为 5226ea3 / e82bb6e | 当前代码已领先 28 个提交 |

## C. 作品介绍文档 2.1 —— 必改

| # | 位置 | 原文 | 应改为 | 依据 |
| --- | --- | --- | --- | --- |
| C1 | 3.7 第 2 段 | 原稿记录后端 745 个 pytest 用例通过、前端 508 个用例…测试数量仍需与技术文档及最终测试报告核对 | 删除整句备注，改为：后端 736 个 pytest 用例、前端 531 个用例（93 个测试文件）均已通过，CI 四项检查全绿 | 745 来自旧 README，且与技术文档的 721 矛盾；实测 736 / 531 |
| C2 | 3.7 第 1 段 | 8 个核心浏览器用例连续 3 轮通过 | 9 个端到端用例全部通过（或注明「核心 8 条」并删掉轮次） | `frontend/e2e` 9 个 spec / 13 个 test；测试报告无「连续 3 轮」记录 |
| C3 | 3.7 第 1 段 | Mock 测试完成 22 项状态码和错误码断言 | 删除，或列出具体错误码并注明报告文件名 | 仓库与 `docs/test-reports` 均无该数字出处 |
| C4 | 3.7 第 2 段 | PostgreSQL 13 项集成测试 | 集成测试 5 个用例（pgvector ANN）+ 验收报告逐项核对 | `backend/tests/integration/test_pgvector_ann.py` 仅 5 个 test |
| C5 | 4.4 | 在任务列表中查看负责人、截止时间和处理状态 | 查看任务内容、优先级、截止时间和处理状态；「未指定负责人/截止时间」的说明移到行动项确认环节 | `backend/app/models/task.py` 无 assignee；负责人字段在 `action_item.py` |

## D. 已核对一致，不要改

103 个 HTTP 接口（74 path / 103 operation）、23 张表、33 个迁移、19 个路由模块 / 23 个 service / 19 个 repository、限流 120·登录 10·AI 20·ASR 60、Agent 20 步 600 秒、全局 deadline 90 秒、并发 8 + 熔断 5 次/60 秒/30 秒、分块 800/120、判定阈值 0.6/0.3、12 条意图正则与 0.92/0.62/0.4、13 个工具、历史 6 条/3000 字符、bigram 0.3/top5/4000 字、音频 3600 秒、迁移 0028 优先级、0033 待确认唯一索引、同步每页 100/最多 20 页、价目 0.15/0.60、SSE 心跳 15 秒、告警 P95 3 秒/5000 行/60 秒冷却。

## E. 落地状态（2026-12-19）

- 技术文档：`docs/OpenMIND-技术文档2.3.docx`（由 2.2 修订，A 节 14 条 + B 节 3 条已应用）
- 作品介绍文档：`docs/OpenMIND-作品介绍文档2.2.docx`（由 2.1 修订，C 节 5 条已应用）
- 旧版 `docs/archive/OpenMIND-技术文档5.0.docx` 已归档，仓库只保留一份现行版
- 修订方式：直接改写 docx 内 `document.xml` 的文本节点，并复制 `intent_router` 行插入表 4-1 的 `premise_check` 行；图片与样式未动
- 遗留：文档内截图为旧界面（Hero 带按钮、流程页「上一步」），需在提交前重拍替换

