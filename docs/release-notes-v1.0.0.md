# v1.0.0 封版说明（2026-12-19）

OpenMIND · AI 个人会议助理，参赛提交版。本版为功能冻结版本，只做文档与发布收口，不再引入新功能。

## 交付内容

| 类型 | 文件 |
| --- | --- |
| 技术文档 | `docs/OpenMIND-技术文档2.3.docx` |
| 作品介绍文档 | `docs/OpenMIND-作品介绍文档2.2.docx` |
| 文档勘误记录 | `docs/test-reports/doc-errata-2026-12.md` |
| 历史文档 | `docs/archive/OpenMIND-技术文档5.0.docx` |
| 界面截图 | `docs/assets/*.png`、`docs/assets/architecture.svg` |

## 能力范围

- 会议：创建、编辑、归档、删除、内置与自定义纪要模板
- 资料：PDF/DOCX/TXT 上传解析、分块索引、个人知识库、本地目录同步
- 会前：速览卡、议程、发言稿、准备清单
- 会中：记录打点、浏览器录音与上传转写、SSE 流式问答与来源标注
- 会后：纪要草稿生成与确认、DOCX 导出、行动项提取与转个人任务、未解决问题跟踪
- AI：按用途路由模型、BYOK + Fernet 加密、RAG 低分带 Judge 复核、自研声明式 Agent 工作流
- 运维：数据库队列异步任务、限流、熔断、调用审计、`/metrics`

## 质量门禁（本版实测）

| 项 | 结果 |
| --- | --- |
| 后端 `ruff check .` | All checks passed |
| 后端 `pytest` | 收集 736，731 passed / 5 skipped / 0 failed |
| 前端 `npm run typecheck` | 通过 |
| 前端 `npm run lint` | 通过 |
| 前端 `npm run test` | 93 文件 / 531 用例全部通过 |
| 前端 `npm run build` | 通过（dist 构建成功） |
| 端到端 | 9 spec / 13 用例；本机未配置模型密钥时 `core-flow` 按设计跳过 |
| CI | PR #73 四项检查全绿 |

## 部署（三步）

```bash
cp docker/.env.example docker/.env      # 按需填写 SECRET_KEY 与模型配置
docker compose -f docker/compose.dev.yml up -d --build
docker compose -f docker/compose.dev.yml exec backend alembic upgrade head
```

浏览器访问 `http://localhost:5173`，注册后在「设置 → 模型」填写 OpenAI 兼容的 API Base、Key 与模型名。需要本地转写时启用 `asr` profile（FunASR，端口 10096）。

## 已知限制

- 长音频不做自动分段，不支持说话人分离；句级片段不等于音频分段
- 限流、并发闸门与熔断状态保存在进程内，多实例不共享
- 异步队列依赖单实例 worker，吞吐与横向扩展有限
- 无 refresh token、多租户与组织级权限
- 本地工作区依赖 File System Access API，目前主要支持桌面 Chromium
- 多轮历史只用于 Agent 会话，转写内容尚未进入向量库

## 升级与回退

升级执行 `alembic upgrade head`，必要时 `python scripts/reindex_all.py` 重建索引；回退前确认迁移与上一版本兼容，数据库结构以迁移文件为准（0001—0033）。
