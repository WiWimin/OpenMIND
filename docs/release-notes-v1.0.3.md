# OpenMIND v1.0.3 发布说明

- 发布日期：2026-12-23
- 版本号：`1.0.3`（`frontend/package.json`、`frontend/package-lock.json`、`backend/pyproject.toml`、FastAPI `version` 已对齐）
- 上一版本：`v1.0.2`

## 本版修复

### 1. 取消个人任务后无法删除会议（死锁）

- 现象：会议存在由行动项转换的任务时删除被拒；按提示去任务区「删除」任务（实为置为 `cancelled`）后，再次删除会议仍然 `409`，会议永久不可删。
- 原因：会议删除校验统计该会议下**所有**任务（含已取消），且已完成任务没有任何可删除入口。
- 修复：
  - 校验只拦 `todo` / `in_progress`，错误码细节改为 `meeting_has_active_personal_tasks`，提示语给出可执行路径；
  - 删除会议时：已取消任务物理清理，已完成任务保留并把 `meeting_id`、`action_id` 置空（解除待删对象的外键引用）；
  - 任务先于行动项释放，避免 `task.action_id → action_items` 外键冲突。

### 2. 取消任务后行动项悬空

- 现象：行动项转任务后状态为 `converted`，任务被取消后行动项仍停在 `converted`，既不能删除也不能重新转任务。
- 修复：取消任务时把来源行动项退回 `confirmed`，并把任务的 `action_id` 置空以释放唯一约束；随后可重新转任务（生成新任务）或删除行动项。

## 文档

- 新增 [`doc-errata-2026-12-23.md`](test-reports/doc-errata-2026-12-23.md)：技术文档 2.3 / 作品介绍文档 2.3 与当前代码基线的事实核对（A 必改 / B 建议统一 / C 作品介绍必改 / D 已核对无误）。
- `docs/api.md` 同步更新会议删除拦截条件与任务取消语义。
- 仓库内作品介绍稿更新为 2.3 版，README 引用同步。

## 质量门禁（本机实测）

| 项 | 结果 |
| --- | --- |
| 后端 `ruff check .` | 通过 |
| 后端 `pytest` | 全量通过（780 项，5 项按设计跳过） |
| 前端 `npm run typecheck` | 通过 |
| 前端 `npm run lint` | 通过 |
| 前端 `npm run test` | 98 个文件 / 574 个用例通过 |
| 前端 `npm run build` | 通过 |

新增回归用例：

- `test_delete_meeting_after_task_cancelled`、`test_delete_meeting_keeps_completed_task_detached`（`tests/api/test_meeting_cascade.py`）
- `test_cancel_task_reopens_action_item`、`test_cancel_task_allows_deleting_action_item`（`tests/api/test_action_items.py`）
- 同步更新 `test_permissions.py`、`test_e2e_flow.py` 中关于“已完成任务阻塞删除”的旧断言

## 已知边界

- 会议删除为硬删除，无回收站；录音、资料文件与本地同步目录一并清除。
- `tests/fixtures/meetings` 的二进制语料（音频、docx/pdf/xlsx/pptx）按 `.gitignore` 不入库，需用 `build/` 下脚本重建。
- 云端 ASR、并发压测、跨浏览器兼容性、真实磁盘目录读写仍未纳入自动化覆盖，以 [`local-workspace-sync-acceptance.md`](test-reports/local-workspace-sync-acceptance.md) 人工验收。
