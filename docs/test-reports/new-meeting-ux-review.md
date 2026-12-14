# OpenMIND 三阶段工作页 UX 走查评测与改动清单

- 评测日期：2026-12-14
- 评测范围：会前会后三条主链路页面——**资料预处理**（preprocess）、**实时录音转写**（asr）、**会后智能处理**（minutesGenerate）
- 评测方式：源码走查 + 组件行为与可访问性（AX）状态核对 + 前端单元测试回归；本次环境浏览器视口不可用，未取得可视化截图，观感结论以组件样式、设计令牌与结构为准
- 测试基线：前端 `93` 个 spec 文件 / `529` 个用例全部通过（`npm run test`）
- 结论口径：已落地项以当前工作区源码为准；后端依赖项明确标注「需后端配合」，不在前端单端闭环；契约字段/接口以 `api.md`、`database.md`、`ai-design.md` 为准，本文不重复声明

## 一、页面职责与对应源码

| 阶段 | 路由 stage | 主视图 | 主要复用组件 |
| --- | --- | --- | --- |
| 资料预处理 | `preprocess` | `views/newMeeting/PreprocessView.vue` | `MaterialUploader`、`MaterialSection`、`AgentChat`、`ModePicker`、`ModelPickerPopover`、`TemplatePickerPopover` |
| 实时录音转写 | `asr` | `views/newMeeting/AsrView.vue` | `TranscriptStream`、`AgentChat`、`ErrorMessage`、`EmptyState`、`LoadingSpinner` |
| 会后智能处理 | `minutesGenerate` | `views/newMeeting/MinutesGenerateView.vue` | `AgentDocDrawer`、`MinutesSection`、`ActionItemSection`、`AgentChat` |

## 二、总体观感与操作评价

**观感基线**：整体为 B 端/学术风格——浅灰底（`#f6f8fb`）、白色轻卡片、1px 发丝边框、单一主蓝（`#155eef`）、留白充足；未发现花哨渐变堆砌或冗余小字。三页共用 `AgentChat` 对话壳与 `StageShell` 步骤外壳，视觉与节奏一致。

**操作主线**：创建会议 → 导入资料 → 会前准备 → 会中记录与问答 → 生成纪要 → 提取行动项 → 个人任务跟进。三页在流程上可前后衔接（预处理提供跳转转写的 CTA，会后页从记录与纪要收敛产出）。

本轮走查重点定位的是：**进入页面后历史内容是否回显、多目标对象是否可切换、失败是否可见可重试、空态与加载态是否清晰、写操作在只读场景是否被隐藏、快捷操作是否可达**。

## 三、已落地问题与修复清单

### 3.1 P1（核心闭环体验，已落地）

| 编号 | 问题 | 落地改动 | 涉及源码 |
| --- | --- | --- | --- |
| P1-1 | 预处理准备稿进入/刷新后不拉取已保存版本，`lastPreparation` 仅由 Agent 回调或确认填充，刷新即丢失回显 | 进入页面 / 切换会议时调用准备稿列表接口回填最新一版，补加载骨架与失败重试 | `PreprocessView.vue`（`loadPreparation`、`prepLoading`/`prepError`）、`api/preparations.ts` |
| P1-2 | 转写页多条音频/文稿只展示第一条，无切换入口 | 内容流上方新增音频/文稿切换条，显示文件名 + 状态徽章，可切换选中音频；选中项主色描边浅蓝底高亮 | `AsrView.vue`（`audio-switch`、`selectAudio`、`selectedAudio`） |
| P1-3 | 会后归档抽屉内仍渲染保存/确认/编辑等写按钮，只读透传不彻底 | `AgentDocDrawer` 新增 `readonly` prop 并透传到 `MinutesSection`/`ActionItemSection`；归档态传入只读 | `AgentDocDrawer.vue`、`MinutesSection.vue`、`ActionItemSection.vue`、`MinutesGenerateView.vue` |
| P1-4 | 会后产出物只散落在对话流，主视图缺少常驻汇总 | 主栏顶部新增三格概览卡（纪要状态、行动项总数·待确认、待解问题未解决数），纪要/行动项可点击直达抽屉；关闭抽屉回刷计数；响应式 3/2/1 列 | `MinutesGenerateView.vue`（`overview`、`loadOverview`、`closeDrawer`） |

### 3.2 P2（流程与操作顺滑度，已落地）

| 编号 | 问题 | 落地改动 | 涉及源码 |
| --- | --- | --- | --- |
| P2-1 | 预处理准备稿不可重新生成；摘要/清单过长被截断无展开入口 | 准备稿卡片补「重新生成」按钮（复用 `preprocess.checklist` 快捷动作走原 prepare 流程）；摘要超 220 字或清单超 4 项时显示「展开全部 / 收起」 | `PreprocessView.vue`（`regeneratePreparation`、`prepExpanded`、`canExpand`） |
| P2-2 | 转写补充记录表单收起即清空草稿；上传前看不到类型与大小限制提示 | 表单收起时保留草稿，仅取消或保存成功才清空；上传入口前置类型 + 20MB 大小提示 | `AsrView.vue`（`toggleComposer`/`cancelComposer`、`composerContent`、上传提示行）、`constants/upload.ts` |
| P2-3 | 转写页多处操作类错误分散在原位，不易察觉 | 上传 / 音频操作 / 记录保存三类操作错误归并到顶部统一错误区块并带环节标签；列表加载类错误保留原位并可重试 | `AsrView.vue`（`errorItems` computed、`asr-errors` 区块） |
| P2-4 | 预处理完成后缺少进入转写的明确引导 | 左栏底部新增满宽主按钮「下一步：开始录音转写」，携带 `meetingId` 跳转 ASR 页；归档隐藏、无会议禁用 | `PreprocessView.vue`（`goAsr`） |
| P2-5 | 转写工具条主操作与次要操作主次不清 | 第二组（选中音频的重试/确认/删除）与主操作组之间加分隔竖线；主操作实心 primary，其余 ghost，删除红色文字弱化 | `AsrView.vue`（工具条 `work-card__tools--group`） |
| P2-6 | 文字标记只能鼠标点选，键盘不可达 | 抽出 `selectionInBody()` 复用；新增快捷键 `1/m`=重点、`2/d`=决议、`3/q`=疑问；输入框/文本域/contenteditable 内不响应；标记按钮补 `aria-keyshortcuts` 与 `title` | `AsrView.vue`（`onBodyKeydown`、`selectionInBody`、标记按钮） |

### 3.3 P3（观感细节与状态反馈，已落地）

| 编号 | 问题 | 落地改动 | 涉及源码 |
| --- | --- | --- | --- |
| P3-1 | 转写空列表时仍显示「N 条」计数；空态文案与标题重复 | 无内容时隐藏计数徽章；两段空态文案各自定位、不再重复强调 | `AsrView.vue`（`timeline-head__count` 条件、两处 `EmptyState`） |
| P3-2 | 无语音占位分段与失败分段视觉上与正常文本无区分 | `TranscriptEntry` 增加 `empty` 标记；无语音占位分段用弱化斜体 + 虚线边框，失败分段用红色弱底 + 红边框 + 红色左条 | `TranscriptStream.vue`、`AsrView.vue`（分段标注）、`types/audio.ts` |
| P3-3 | 模式 / 模型 / 模板选择缺少说明，新用户不清楚 Plan/Build 与模型路由区别 | 模式面板顶部补 Plan/Build 区别说明；模型面板顶部补「未选择按用途自动路由、来源与密钥在配置管理」说明；模板选择 title 补充其控制纪要/准备稿排版结构；各触发器 title 同步补充 | `ModePicker.vue`、`ModelPickerPopover.vue`、`TemplatePickerPopover.vue` |
| P3-4 | 会后概览卡首次拉取计数期间直接显示「未生成 / 0 条」，易被误判为无产出 | 首次加载期间概览卡显示 shimmer 骨架并暂禁直达按钮；抽屉关闭回刷时保留旧数据、不闪骨架；加载完成才显示真实计数 | `MinutesGenerateView.vue`（`overviewLoaded`、`overviewBooting`、骨架条样式） |

### 3.4 早期基础修复（历史批次，已随前序迭代落地）

CSS 变量补齐、步骤进度条、会议切换下拉、隐藏页面补设置入口、草稿本地保留、弹窗焦点圈定与归还、表头键盘可达、密码可见性与表单校验、清空对话二次确认、通知失败可见化与重试、上传限制前置提示、空态视觉统一、时区与逾期核对、密码强度分级等。这些项不在三页本次走查范围内，作为既有基线保留。

## 四、后端依赖遗留（前端单端暂无法闭环）

| 编号 | 遗留项 | 现状与卡点 | 闭环所需后端配合 |
| --- | --- | --- | --- |
| B-1 | 润色（polish）建议就地采纳 | `PolishDiffPanel` 为只读预览，无法在抽屉内直接把建议落到纪要正文 | 提供建议采纳/落库接口 |
| B-2 | 纪要多版本切换 / 历史对比 | `MinutesSection` 只选中最新一版（`items[0]`），无历史版本列表与对比 | 提供版本列表接口与版本详情 |
| B-3 | 资料详情解析正文预览 | 材料详情弹窗仅展示元数据；后端材料对象响应 schema 不返回解析正文 `content`，前端无正文数据来源 | 材料对象/详情接口补返回解析正文（或提供预览接口） |

> 上述三项在后端接口就绪前，前端不凭空构造正文或版本数据。

## 五、复核后无需改动的项

- **列表/抽屉加载态**：预处理准备稿、转写音频列表、转写记录列表、抽屉内纪要 Section、行动项 Section 均已具备 `LoadingSpinner` 加载指示与失败重试；会后概览卡的首屏骨架已在 P3-4 补齐。
- **跨页空态一致性**：`EmptyState` 组件样式统一（虚线框 + 标题 + 描述 + 动作槽）；各空态文案均给出下一步动作，定位不重复。仅「汇总在这里 / 出现在这里」存在措辞细微差异，不影响理解，暂不统一。
- **归档只读链路**：归档会议在三页分别隐藏上传/录音/写操作入口，抽屉写操作经 `readonly` 透传隐藏。

## 六、暂缓与限制项

| 项 | 状态 | 说明 |
| --- | --- | --- |
| 弹窗背景 inert（背景元素不可聚焦/不可读屏） | 暂缓 | 曾实现弹窗 Teleport 到 body + 背景 inert，导致 Vue Test Utils 在 wrapper 内查不到 Teleport 节点，16 个 spec / 46 用例报错；已回退为内联渲染（保留焦点圈定与归还）。未配套改造相关测试前不再尝试 Teleport/inert。 |
| 概览计数分页口径 | MVP 可接受 | 概览卡按 `page_size=100` 拉取，MVP 单场会议量级够用；若单场行动项/问题过百，需改为分页计数。 |
| 浏览器可视化验收 | 未执行 | 本次环境视口不可用，观感结论来自源码与样式令牌；最终视觉态建议在真实浏览器人工过一遍。 |

## 七、校验记录

| 命令（`frontend/` 下，PowerShell） | 结果 |
| --- | --- |
| `npm run typecheck`（`vue-tsc --noEmit`） | 通过，exit 0 |
| `npm run lint`（`eslint .`） | 通过，exit 0 |
| `npm run test`（`vitest run`，jsdom） | 通过，`93` 文件 / `529` 用例全部通过 |

测试输出中 `window.scrollTo not implemented`、`RouterLink` 未解析、`Symbol(router) not found` 为 jsdom/测试桩既有噪声，非本次改动引入，不影响断言结果。

## 八、关键源码位置索引

- 预处理：`frontend/src/views/newMeeting/PreprocessView.vue`
- 转写：`frontend/src/views/newMeeting/AsrView.vue`
- 会后：`frontend/src/views/newMeeting/MinutesGenerateView.vue`
- 抽屉与分区：`frontend/src/components/AgentDocDrawer.vue`、`MinutesSection.vue`、`ActionItemSection.vue`
- 转写流：`frontend/src/components/TranscriptStream.vue`
- 选择器：`frontend/src/components/ModePicker.vue`、`ModelPickerPopover.vue`、`TemplatePickerPopover.vue`
- 类型与状态：`frontend/src/types/audio.ts`、`frontend/src/utils/statusLabels.ts`
- 上传约束：`frontend/src/constants/upload.ts`
- 契约事实来源：`docs/api.md`、`docs/database.md`、`docs/ai-design.md`
