# 参赛文档勘误清单（技术文档 2.3 / 作品介绍文档 2.3）

- 核对时间：2026-12-23
- 核对对象：`技术文档2.3(1).docx`、`OpenMIND-作品介绍文档2.3(1).docx`
- 代码基线：`main` = `aa50254`（v1.0.2，含本地同步收尾、E2E 修复、专家分支回收）
- 上一版勘误：`docs/test-reports/doc-errata-2026-12.md`（基线 `5226ea3`），本清单只列**相对现状**仍需改的位置
- 使用方式：只改下面列出的位置；`D` 节已逐项核对一致，**不要动**

## A. 技术文档 2.3 —— 必改

| # | 位置 | 原文 | 应改为 | 依据 |
| --- | --- | --- | --- | --- |
| A1 | 1.4 代码规模 | 按 5226ea3 统计：后端应用 19,294 行、后端测试 11,567 行、前端 TS+Vue 30,706 行 | 按最终提交 aa50254（v1.0.2）统计：后端应用 19,954 行、后端测试 12,181 行、前端 TS+Vue 32,051 行 | 同一口径（非空行）在 `5226ea3` 复算得 19,294 / 11,567 / 30,706，与原文一致；在 `aa50254` 复算得 19,954 / 12,181 / 32,051。文档正文其余处按"当前版本"叙述，统计口径应同步到最终提交 |
| A2 | 1.4、6.4.1 | 数据库包含 33 个 Alembic 迁移；迁移按 0001—0033 编号管理 | 34 个迁移，编号 0001—0034 | `backend/alembic/versions/` 现有 34 个迁移文件，head 为 `0034_material_parse_meta`（资料图片识别元信息） |
| A3 | 3.2 功能模块 | 19 个路由模块、23 个 service 模块、19 个 repository 模块 | 20 个路由模块、24 个 service 模块、19 个 repository 模块 | `backend/app/api/v1/` 除聚合器 `router.py` 外有 20 个端点模块（较基线新增 `search.py`）；`backend/app/services/` 24 个（新增 `search_service.py`）；`repositories/` 19 个不变 |
| A4 | 6.2、表 6-1 | 后端 736 个 pytest 用例、测试代码 11,567 行 | 后端 779 个 pytest 用例（66 个测试文件）、测试代码 12,181 行 | `python -m pytest --collect-only -q` 逐文件计数汇总 = 66 文件 / 779 项；`backend/tests` 非空行 12,181 |
| A5 | 表 6-1、6.3 | 531 个 Vitest 用例（93 个测试文件） | 574 个用例（98 个测试文件） | `npm run test`：98 passed / 574 passed |
| A6 | 表 6-1 端到端行 | 9 个 spec / 13 个 test；`local-workspace.spec.ts` 2 个用例；本地目录已有 10 步人工验收记录 | 9 个 spec / 14 个 test；`local-workspace.spec.ts` 3 个用例；人工验收改为 `docs/test-reports/local-workspace-sync-acceptance.md`（13 步） | `frontend/e2e/` 各 spec 用例数：ai/audio/auth/core/minutes/model/task 各 1、live-recording 4、local-workspace 3，合计 14；旧 10 步清单已标注"切勿据此验收" |
| A7 | 5.5（4）写入权限 | 资料、记录、行动项和问题允许新增及修改；纪要仅允许回写修改 | 资料仅允许新增（不支持本地改写）；纪要仅允许修改；记录、行动项、问题支持新增与修改 | `frontend/src/services/localSync/reconcile.ts`：`canPushCreate` = material/record/action_item/issue，`canPushUpdate` = minutes/record/action_item/issue |
| A8 | 表 6-1 结果列 | 通过（CI 与本地全量一致） | 通过（本地四项门禁实测；CI 以最新提交状态为准） | 本次核对复现：后端 `ruff check .` 通过、`pytest tests/unit` 462 项通过、`test_meeting_cascade.py` 4 项通过；前端 typecheck / lint / 574 用例 / build 通过。GitHub Actions 结论未取得（API 403 限流），不宜写"CI 与本地全量一致" |

## B. 技术文档 2.3 —— 建议统一

| # | 位置 | 现状 | 建议 | 依据 |
| --- | --- | --- | --- | --- |
| B1 | 5.2 资料处理 | 只写 PDF/DOCX/TXT 文本解析，未提表格与图片 | 补一句能力：DOCX 表格按 Markdown 表结构保留（含 `parse_meta` 的 `table_count` / `table_row_count`）；文档内嵌图片与扫描页走 BYOK 视觉模型识别，默认开启（`vision_ocr_enabled`），最多 8 张、单张 ≤8MB、长边压到 1600、输出 ≤1024 token，模型不可用时降级保留原文并标注 | `backend/app/ai/parsers/docx_parser.py`、`backend/app/ai/vision/{client,extractor,service}.py`、`backend/app/core/config.py` |
| B2 | 4.4 | 声明式工作流引擎"约 350 行" | 写"约 310 行（不含空行）"或明确"含注释约 350 行" | `backend/app/agent/workflow.py` 非空行 312 |
| B3 | 5.5（2）目录结构 | 目录"分别保存资料、记录、纪要、行动项、问题和音频"，`manifest.json` 按相对路径记录 | 明确"音频文件可写入目录并按单文件上传/下载，但不参与增量对账快照" | `runSync.ts` 远端快照只构造 material / minutes / record / action_item / issue 五类；audio 仅在单文件上传下载分支出现 |
| B4 | 全文 | 功能清单未提顶部全局搜索 | 如需与产品一致，可在 5.7 或功能模块补一句"跨会议/记录/纪要/资料/任务的全局搜索" | `backend/app/api/v1/search.py`、`backend/app/services/search_service.py`、`frontend/src/components/CommandPalette.vue` |

## C. 作品介绍文档 2.3 —— 必改

| # | 位置 | 原文 | 应改为 | 依据 |
| --- | --- | --- | --- | --- |
| C1 | 3.1 | 当前版本包含 103 个 HTTP 接口、23 张数据表和 33 个数据库迁移版本 | 103 个 HTTP 接口、23 张数据表、34 个数据库迁移版本 | OpenAPI：`/api/v1` 下 74 path / 103 operation（与原文接口数一致）；迁移数 34 |
| C2 | 3.7 第 2 段 | 后端 736 个 pytest 用例、前端 531 个用例（93 个测试文件）均已通过，CI 四项检查全绿 | 后端 779 个 pytest 用例、前端 574 个用例（98 个测试文件）；四项门禁（typecheck / lint / test / build）本地实测通过，CI 以最新提交状态为准 | 同上 A4 / A5 / A8 |
| C3 | 3.7 第 1 段 | 9 个端到端用例全部通过 | 9 个 spec / 14 个 test；本轮实测仅 `local-workspace.spec.ts` 3 条通过，`core-flow.spec.ts` 在未配置 Embedding/模型密钥的环境按设计跳过，其余未执行 | 本机 `npx playwright test`：local-workspace 3 passed；core-flow 1 skipped（`prepareModelAccess` 返回 BLOCKED） |
| C4 | 4.5 图 4-9 题注 | 会议管理：分类导航、会议卡片与状态标记 | 会议管理：分类树导航、会议列表（表格行）与状态标记 | `frontend/src/components/meetings/MeetingTable.vue`：列表为 `.meeting-list` 表格行（名称 / 分类 / 会议时间 / 状态），卡片样式已随会议管理改版移除；图需重拍 |
| C5 | 3.7 第 2 段 | 云端 ASR、并发压测、跨浏览器兼容性和本地目录实际读写尚未覆盖 | 保留，但补一句"本地目录同步以合成目录句柄在 Playwright 中验证，真实磁盘读写仍待人工验收" | `frontend/e2e/local-workspace.spec.ts` 用 `page.addInitScript` 注入合成 `showDirectoryPicker` 句柄 |

## D. 已核对一致，不要改

- 23 张业务表；`/api/v1` 74 path / 103 operation
- 限流：总 120、登录 10、AI 20、ASR 60 次/分钟；JWT 有效期 1440 分钟
- 上传单文件 20MB；音频上限 3600 秒；SSE 心跳 15 秒
- 分块 800 / 重叠 120；向量 1024 维；HNSW `ef_search=40`、过采样 4、候选上限 200
- Judge：阈值 0.6 / 0.3、top3 候选、16 token；`rag_judge_enabled` 默认开
- Agent：20 步 / 600 秒、全局 deadline 90 秒、并发闸门 8、熔断 5 次 / 60 秒 / 30 秒、`_MIN_REMAINING_S=0.05`
- 12 条意图正则（0.92 / 0.62 / 0.4）；13 个工具；14 个 AI 场景（含 `premise_check`）；两条工作流
- 内置模板 10 套 = 6 套通用文档 + 4 套场景；分类字段 会前 / 会后 / 通用
- 历史 6 条 / 3000 字符；记录 bigram 覆盖率 0.3 / top5 / 4000 字；记忆中心裁剪 500 字
- 任务队列：worker 并发 2、最多 3 次、30 分钟回收；同步每页 100、最多 20 页
- 错误码 `SYNC_CONFLICT` / `IDEMPOTENCY_KEY_REUSED` / `MODEL_CONFIG_REQUIRED` / `MODEL_INPUT_TOO_LONG` 均存在
- 16 个 `*_enabled` 开关；迁移 `0028_task_priority`（优先级）、`0033_agent_pending_unique`（待确认唯一索引）
- pgvector 扩展实测 0.8.6（容器内 `select extversion`）；Python 客户端 `pgvector>=0.3`
- 集成测试 5 个用例（`tests/integration/test_pgvector_ann.py`）
- 检索评测：18 篇语料 / 36 正样本 / 16 负样本 / Hit@5 0.972 / MRR 0.944 / 负样本拦截 16-16
- 前端版本：Vue 3.5 / TS 5.6 / Vite 5 / TipTap 3 / docx 9 / Pinia 2 / axios 1.7
- bcrypt 约束 `>=4.0,<4.1`；`SECRET_KEY` 启动校验；`allow_global_fallback`、`allow_private_model_endpoints` 默认关闭

## E. 复核命令

```powershell
# 代码规模（非空行）
Get-ChildItem backend/app -Recurse -Filter *.py | Get-Content | Where-Object { $_.Trim() } | Measure-Object
Get-ChildItem backend/tests -Recurse -Filter *.py | Get-Content | Where-Object { $_.Trim() } | Measure-Object
Get-ChildItem frontend/src -Recurse -Include *.ts,*.vue | Get-Content | Where-Object { $_.Trim() } | Measure-Object

# 迁移 / 模块
(Get-ChildItem backend/alembic/versions -Filter *.py | Where-Object { $_.Name -notlike '__init__*' }).Count
(Get-ChildItem backend/app/api/v1 -Filter *.py | Where-Object { $_.Name -ne '__init__.py' }).Count
(Get-ChildItem backend/app/services -Filter *.py | Where-Object { $_.Name -ne '__init__.py' }).Count

# 测试规模
cd backend; .venv\Scripts\python.exe -m pytest --collect-only -q
cd ..\frontend; npm run test

# 接口规模
cd backend; .venv\Scripts\python.exe -c "import sys;sys.path.insert(0,'.');from app.main import create_app;a=create_app().openapi()['paths'];v=[p for p in a if p.startswith('/api/v1')];print(len(v), sum(len(a[p]) for p in v))"
```
