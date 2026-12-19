# 远端仓库历史遗留清查与删除建议（2026-12-19）

- 核查对象：`origin/main` @ `029110f`（v1.0.0）
- 跟踪文件：**939 个 / 53.0 MB**
- 可清理：**约 34 MB、210 个文件**（占跟踪体积 64%）
- 口径：只统计已被 git 跟踪（`git ls-tree -r -l origin/main`）的文件，不含 `.gitignore` 内的本地产物

## 一、总览

| 组 | 位置 | 数量 | 体积 | 引入提交 | 结论 |
|---|---|---|---|---|---|
| A | 根目录 5 份参赛文档副本 | 5 | 4.8 MB | `00f8054` 2026-12-12 | 删 4 留 0（8.4 归档） |
| B | `intro_doc_style_work/` | 36 | 2.3 MB | `00f8054` 2026-12-12 | 整目录删 |
| B | `techdoc8_review_work/` | 39 | 4.3 MB | `00f8054` 2026-12-12 | 整目录删 |
| C | `docs/techdoc-5.0/` | 54 | 2.1 MB | `b18d9e9` 2026-11-04 起 | 归档 |
| D | `docs/test-review/` | 43 | 0.2 MB | `ec2bcda` 2026-11-04 | 归档 |
| E | `docs/assets/design/` | 15 | 20.3 MB | `0b86809` 2026-11-16 | 整目录删 |
| F | `scripts/process_ip_assets.py` | 1 | <0.1 MB | `f4240fc` 2026-11-01 | 删（E 的生成脚本） |

## 二、逐项明细

### A. 根目录参赛文档副本（`00f8054 chore: snapshot before UX optimization`，2026-12-12）

| 文件 | 大小 | 判断依据 |
|---|---|---|
| `OpenMIND-作品介绍文档.docx` | 1.71 MB | `docs/OpenMIND-作品介绍文档2.2.docx` 的旧副本 |
| `OpenMIND-作品介绍文档-优化版.docx` | 1.71 MB | 同上旧副本；**正文含公网 IP 与演示账号 `testUser` / `123456`** |
| `OpenMIND-作品介绍文档-改版.md` | 24 KB | 上述 docx 的 Markdown 版，无引用 |
| `OpenMIND-技术文档-8.4.docx` | 1.28 MB | 另一条线：标题"年轮（OpenMIND）"、九章结构，与 2.3 不属同一版本序列；内含"年轮"章节结构可能仍有价值 → 归档 |
| `OpenMIND-演示视频口播稿.docx` | 41 KB | 与 `docs/competition-demo-script.md` 重复，且口径更旧（6 分钟 vs 现稿 5–8 分钟） |

**建议**：删除 4 个（3 份介绍文档 + 口播稿）；`技术文档-8.4.docx` 移入 `docs/archive/`。

### B. 两个临时工作目录

- `intro_doc_style_work/`（36 文件）：`apply_style.py`、`canvas_*.json`、`h5.json/xml`、`read_d0..d5.txt`、`probe_table.py`、`toc_page*.json` —— 排版调试过程的脚本与解析中间物。
- `techdoc8_review_work/`（39 文件）：`arch_build.py` / `arch_logic.py` / `arch_visual.py`、`arch_diagram_v2.*`、`architecture_fixed.svg`、`media/word/media/image1..4.png`、`page45.json`、`paras.txt` —— 8.4 文档架构图的生成脚本与导出中间物。

两者均**无任何 md 文档引用**，是 12-12 快照时把本机工作目录一起提交进来的。

**建议**：整目录删除；`.gitignore` 追加 `*_work/`。

### C. `docs/techdoc-5.0/`（2026-11-04 → 2026-11-11）

内容：3 份 5.0 正文稿（`.md` 及 `-review2`、`-final-review`）、3 份评审要求符合性检查表、6 份测试报告（`00-code-baseline` … `06-e2e-test-report`）、7 张架构图（`diagrams/*.drawio/.svg/.png`）、21 份原始测试日志（`test-logs/`）。

- 5.0 正式 docx 已归档在 `docs/archive/OpenMIND-技术文档5.0.docx`，此处为同期中间稿与日志。
- 仓库内唯一外部引用：`tests/README.md:82` 指向 `docs/techdoc-5.0/06-e2e-test-report.md`。
- 其余引用全部是这一包内部互相引用。

**建议**：整目录 `git mv` 到 `docs/archive/techdoc-5.0/`，并把 `tests/README.md:82` 改为 `docs/archive/techdoc-5.0/06-e2e-test-report.md`。若确定评审已结束、不需追溯日志，可直接删除。

### D. `docs/test-review/`（`ec2bcda`，2026-11-04，43 文件）

- 30 份执行日志：`logs/e2e-round-1..3.log`、`logs/frontend-vitest*.log`、`logs/backend-pytest.log` 等。
- 4 份报告：`test-execution-report.md`（8/8 复核记录）、`teammate-success-evidence.md`、`techdoc5.0-code-review.md`、`techdoc-revision-list.md`。
- `techdoc-revision-list.md` 与现行 `docs/test-reports/doc-errata-2026-12.md` 功能重叠。

**建议**：随 C 一起归档到 `docs/archive/test-review/`；`techdoc-revision-list.md` 可删。

### E. `docs/assets/design/`（`0b86809`，2026-11-16，15 文件 / 20.3 MB）

早期 IP 形象与首页手绘参考：`function1.jpeg`、`function2.jpeg`、`function3.png`、`funtionthree.jpeg`（文件名拼写错误，与上一张重复）、`homepage-ip.jpeg`、`homepage-reference.jpeg`、`input-ip.jpeg`、`ip.png`、`logo.jpeg`、`memory-ip.jpeg`、`new-ip.jpeg`、`new.jpeg`、`newfunction.jpeg`、`registerbg.jpeg`、`task.jpeg`。

- 全仓 md 中无一处引用（README 用的 `docs/assets/*.png` 是另一层目录）。
- 单这一目录占全库跟踪体积 **38%**。
- `scripts/process_ip_assets.py` 是这批图的处理脚本。

**建议**：整目录 + 处理脚本删除。若想留设计过程，压成 1–2 张缩略图放 `docs/assets/`，不要留 20 MB 原图。

### F. 需保留 / 需确认

| 文件 | 判断 |
|---|---|
| `docs/assets/*.png`、`architecture.svg` | **保留**，README 与 `docs/architecture.md` 在引用 |
| `docs/test-reports/assets/responsive/*.png`（10 张） | **保留**，`responsive-layout.md` 的证据 |
| `docs/M00-acceptance.md` | **保留**，`design-baseline.md` 标注为历史归档但仍被引用 |
| `tests/队友测试补充报告.doc` | 随 C 归档（仅被 techdoc-5.0/04、05 引用） |
| `docs/competition-tech-doc-outline.md` | 写作大纲，2.3 定稿后无引用 → 可删（待确认） |
| `tests/` 全目录、`scripts/` 其余文件、`docker/`、`.github/` | **保留**，均为现行工程资产 |

## 三、执行清单（建议一个提交）

```bash
# A 根目录
git rm OpenMIND-作品介绍文档.docx OpenMIND-作品介绍文档-优化版.docx \
       OpenMIND-作品介绍文档-改版.md OpenMIND-演示视频口播稿.docx
git mv OpenMIND-技术文档-8.4.docx docs/archive/

# B 工作目录
git rm -r intro_doc_style_work techdoc8_review_work

# C / D 归档
git mv docs/techdoc-5.0 docs/archive/techdoc-5.0
git mv docs/test-review docs/archive/test-review

# E 设计稿
git rm -r docs/assets/design scripts/process_ip_assets.py

# 忽略规则
echo "*_work/" >> .gitignore
```

提交信息：`chore(m00): 清理历史遗留文档与临时工作目录，收口 v1.0.0 仓库`

## 四、两条必须一起处理的事

1. **`tests/README.md:82` 的引用会失效**，随提交改为 `docs/archive/techdoc-5.0/06-e2e-test-report.md`。
2. **演示账号已公开**：`OpenMIND-作品介绍文档-优化版.docx` 里的 `testUser` / `123456` 与公网 IP 已进入公开仓库历史。删除文件不会让历史消失，**请直接改线上账号密码**，并在部署文档里写明"演示账号首次部署后必须改密"。

## 五、说明：删文件不等于仓库变小

本次清理只让 `main` 的文件树干净，`.git` 历史仍保留旧 blob，`git clone` 体积不变。真要缩体积需要 `git filter-repo` 重写历史 + 强推，**封版期不建议做**；确有需要，等比赛提交结束后单独处理。

## 六、执行状态（2026-12-19）

已按第五节执行：根目录 4 份重复文档删除、`技术文档-8.4.docx` 归档、两个 `*_work/` 目录删除、`techdoc-5.0/` 与 `test-review/` 归档到 `docs/archive/`、`docs/assets/design/` 与 `process_ip_assets.py` 删除。

连带改动：
- `tests/README.md` 的 E2E 证据链接改指 `docs/archive/techdoc-5.0/06-e2e-test-report.md`。
- `.gitignore` 增加 `*_work/`，并把 5.0 期的忽略/保留规则改到 `docs/archive/` 下。
- 新增 `docs/archive/README.md`，声明"评审只看现行 2.3 / 2.2"。
- README 文档索引补入本审计与归档说明。

未处理（需人工）：`testUser` / `123456` 已在公开历史中，删文件无效，**须直接修改线上演示账号密码**。

