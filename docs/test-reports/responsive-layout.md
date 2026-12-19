# 前端响应式改造记录（82rem 限宽不变）

日期：2026-12-15  
范围：`frontend/src` 下的布局 CSS，不涉及业务逻辑、接口与数据。

## 一、改了什么

### 1. 卡片列数改为流式

| 位置 | 改动前 | 改动后 |
| --- | --- | --- |
| `MinutesGenerateView.vue` `.task-cards`（会后页 5 张高频任务卡） | 固定 `repeat(5, …)`，1180 → 3 列、860 → 2 列、600 → 1 列，共 4 段断点 | 桌面恒 `repeat(5, minmax(0,1fr))`，卡片宽度随可用空间连续缩放；≤900 改用 `repeat(auto-fit, minmax(12rem,1fr))` 自动折行 |
| `AgentChat.vue` `.agent-welcome__starters`（欢迎语快捷入口） | 固定 2 列 + 900 断点降 1 列 | `repeat(auto-fit, minmax(16rem,1fr))`，去掉断点覆盖 |
| `PreprocessView.vue`、`TemplateManageView.vue`、`BriefCard.vue` | 已是 `auto-fit/auto-fill` | 保持不变 |

会后页 5 张卡在 1024–1920 全部单行 5 列（卡宽 131–138px），≤900 折成 3+2，600 折成 2+2+1，480 为 2 列。

### 2. 统一高度逻辑（去掉 1180 门槛与聊天区写死高度）

- `WorkspaceLayout.vue`：会议流程页的「撑满视口」从 `@media (min-width: 1180px)` 改为 `min-width: 901px`。此前 1180 以下同一页面会退回文档流，导致 1024/1366(150% 缩放) 与 1920 的高度行为完全不同。
- `MinutesGenerateView.vue`：`min-height: 34rem`（1200 断点）与 `28rem`（600 断点）合并为 ≤900 的 `26rem`；宽屏由 flex 撑满，不再写死聊天区高度。
- 窄屏（≤900）仍保持文档流 + 自然滚动，避免平板上把整页锁死在一屏里。

### 3. 断点收敛到 600 / 900 / 1200

原先散布 12 个断点值（1180/1080/960/900/860/768/760/720/640/600/560/480），本次按语义归并：

- `1180`、`1080` → `1200`
- `960`、`900`、`860`、`768`、`760`、`720` → `900`
- `640`、`600`、`560` → `600`
- `480` → `600`（原 480 仅用于表单弹窗最窄档，并档后样式一致）
- 会后页原 1200/860/600 三段卡片覆盖随流式布局删除

涉及 22 个文件：`main.css`、`WorkspaceLayout`、`DashboardView`、`MeetingManageView`、`TemplateManageView`、`AsrView`、`PreprocessView`、`MinutesGenerateView`、`TasksView`、`MeetingTable`、`AgentChat`、`AgentDocDrawer`、`AgentReasoningPanel`、`AppButton`、`AppPagination`、`CommandPalette`、`FormField`、`FormSelect`、`MeetingFilesPanel`、`MeetingForm`、`MeetingFormDialog`、`PageHeader`。`DashboardView` 里因并档产生的两个相邻 900 块已手工合并为一个。

### 4. 限宽保持 82rem

`.workspace__content { max-width: 82rem }` 未改，符合确认的方案：内容不无限拉宽，两侧留白随屏宽变化。

### 5. 顺带修掉一个真实溢出

`DashboardView` 首页问候语左侧绝对定位、标语居中，用户名较长时会在 1366 直接把「专注高效」压穿。给 `.home__greeting` 加 `max-width: 21rem` + 省略号，长用户名截断，不再与标语重叠。

## 二、实测（Playwright + 真实前后端）

环境：前端 `127.0.0.1:5173`（容器 `openmind-frontend-1`）、后端 `127.0.0.1:8000`，Chromium，真实注册/建会/进入两页。

横向溢出（`documentElement.scrollWidth - clientWidth`，≤1 视为无溢出）：

| 视口 | 主页 | 会议管理 | 资料预处理 | 会后处理 |
| --- | --- | --- | --- | --- |
| 1920×1080 | 0 | 0 | 0 | 0 |
| 1600×900 | 0 | 0 | 0 | 0 |
| 1366×768 | 0 | 0 | 0 | 0 |
| 1280×720 | 0 | 0 | 0 | 0 |
| 1024×768 | 0 | 0 | 0 | 0 |

会后页 5 张任务卡的实测列数：

| 视口宽 | 卡片区宽 | 单卡宽 | 列数 | 行数 |
| --- | --- | --- | --- | --- |
| 1920 | 736 | 138 | 5 | 1 |
| 1440 | 736 | 138 | 5 | 1 |
| 1366 | 736 | 138 | 5 | 1 |
| 1280 | 736 | 138 | 5 | 1 |
| 1024 | 702 | 131 | 5 | 1 |
| 900 | 736 | 237 | 3 | 2 |
| 820 | 736 | 237 | 3 | 2 |
| 700 | 634 | 203 | 3 | 2 |
| 600 | 542 | 265 | 2 | 3 |
| 480 | 422 | 205 | 2 | 3 |

内容区限宽实测：1920 视口下 `.workspace__content` 计算 `max-width` 为 1312px（82rem），与设计一致。

## 三、仍未解决 / 需要设计侧决定

1. **登录/注册页背景是整图 `cover` 裁切**（`registerbg.jpeg`，气泡与鹦鹉都画在图里）。1280×800 时图片按宽度铺满，图内「会中记录」气泡会压到表单卡上；1366×768 时气泡压到鹦鹉脸。CSS 无法单独移动图内元素，需要重出一版适配素材，或改成「图 + 可控浮层」结构。本次未动，避免破坏现有主视觉。
2. **429 会被当成登录失效**：`api/client.ts` 只在 401 时 `clearToken()`，但压测时出现「操作过于频繁」后紧接着跳登录页，怀疑某个 `/auth` 之外接口返回 401 或限流中间件返回 401。属于鉴权语义问题，与布局无关，建议单独确认限流响应码。
3. **1366×768 主页纵向 10px 溢出**（`scrollHeight 778`）：hero 最小高度 + 卡片内边距略超一屏，不产生横向滚动，可后续微调 hero 的 `min-height`。
4. 断点已收敛，但 `.workspace__content` 82rem 上限在超宽屏（2560+）仍会留大片空白，属已确认的取舍。

## 四、验证

- `npm run lint`：通过（Prettier 对 92 个历史文件报格式差异，非本次引入）。
- `npm run typecheck`：通过。
- `npm run test`：93 个文件 / 529 条用例全部通过。
- 视觉核对：1920、1366、1280 三档截图（归档见第五节），覆盖主页、会后处理、资料预处理，另含登录页对照。
- 临时 Playwright 用例（布局检测/会话调试）已删除，不进入仓库。

## 五、截图

归档在 `docs/test-reports/assets/responsive/`：

- `1920-dashboard.png`、`1366-dashboard.png`、`1280-dashboard.png`
- `1920-minutes.png`、`1366-minutes.png`、`1280-minutes.png`（5 卡单行）
- `1920-preprocess.png`、`1366-preprocess.png`、`1280-preprocess.png`
- `1366-login.png`（登录页背景裁切问题证据）
