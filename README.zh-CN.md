# Codex-Copilot

[![Codex Desktop](https://img.shields.io/badge/Codex-Desktop-412991?logo=openai&logoColor=white)](https://openai.com/codex/)
[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](pyproject.toml)
[![许可证](https://img.shields.io/badge/许可证-MIT-f59e0b)](LICENSE)
[![English](https://img.shields.io/badge/Language-English-2563eb)](README.md)

**在 Codex Desktop 里规划、实现和审查代码。** Copilot 先判断任务大小，写好任务文件，派一位便宜的写入代理，做完再由另一位独立审查。额度不够时先停下，不继续花。

[快速上手](#快速上手) · [三个入口](#在-desktop-里怎么用) · [更新记录](CHANGELOG.md) · [兼容性](docs/compatibility.md)

## 项目演示

<p align="center">
  <a href="https://github.com/EricArcha/Codex-Copilot/raw/refs/heads/main/videos/codex-copilot-demo/exports/codex-copilot-intro-web.mp4">
    <img src="videos/codex-copilot-demo/exports/codex-copilot-intro.gif" width="800" alt="Codex-Copilot 工作流：按额度规划、一位写入者、独立审查">
  </a>
</p>
<p align="center">
  <a href="https://github.com/EricArcha/Codex-Copilot/raw/refs/heads/main/videos/codex-copilot-demo/exports/codex-copilot-intro-web.mp4"><strong>播放有声版 · MP4</strong></a>
  &nbsp; · &nbsp;
  <a href="https://github.com/EricArcha/Codex-Copilot/raw/refs/heads/main/videos/codex-copilot-demo/exports/codex-copilot-intro-master.mp4">1080p · 60fps</a>
</p>
<p align="center"><sub>24 秒，演示如何分配任务并检查结果。GIF 预览无声。</sub></p>

## 快速上手

先让 Copilot 为你熟悉的项目写一份计划。你可以先看它准备改什么、怎么验收，再决定是否开发。

### 1. 下载项目

需要 Git、Python 3.11+、已用 ChatGPT 登录的 Codex Desktop，以及 PATH 中可用的 Codex CLI（`codex --version` 能显示版本号）。使用 GPT-6.3 Astra 审查需要 Codex CLI 0.177.1 或更新版本。在终端或 PowerShell 中运行以下命令。已有仓库可以直接进入其目录，按下文的[升级说明](#安装和升级)操作。

```bash
git clone https://github.com/EricArcha/Codex-Copilot.git
cd Codex-Copilot
```

### 2. 安装并检查

选你的系统，逐行执行。第一行预览将要写入的文件和设置。确认内容后运行第二行安装，第三行检查安装状态，不读取账号额度。

**macOS 和 Linux**

```bash
./bin/codex-copilot install --dry-run
./bin/codex-copilot install
~/.local/bin/codex-copilot doctor --skip-quota --json
```

**Windows PowerShell**

```powershell
.\bin\codex-copilot.cmd install --dry-run
.\bin\codex-copilot.cmd install
& "$HOME\.local\bin\codex-copilot.cmd" doctor --skip-quota --json
```

看到 `"installation_state": "complete"` 就说明文件和设置已就位，再确认最外层的 `"ok": true`。若 `chatgpt_login` 未通过，运行 `codex login`，用 ChatGPT 登录后重跑最后一行。其他问题见[安装、升级与排查](skill/codex-copilot/references/install.md)。

### 3. 在自己的项目里试一次

回到 Codex Desktop，打开你想开发的项目，新建聊天。在 Skill 选择器里搜索并选择 `codex-copilot-plan`，试试这条消息。

```text
@codex-copilot-plan 帮我规划一个深色模式，列出要改的文件和验收步骤。先不改代码。
```

轻任务只有一个文件，`.codex-copilot/tasks/<task-id>/plan.md`。重任务在同一位置多一份确认后冻结的 `spec.md`。聊天里只给摘要，步骤和验收命令都在文件里。只规划不会启动开发，也不会自动暂存、提交或推送。

确认方向后，再用主入口发出开发请求。找不到入口时，先检查安装结果，再试一次新聊天。必要时重新加载 Desktop。

## 在 Desktop 里怎么用

完整安装后，在 Desktop 的 Skill 选择器里搜索 `codex-copilot`。三个入口共用一套流程。

| 入口 | 适合的任务 | 示例 |
| --- | --- | --- |
| `@codex-copilot` | 开发、诊断、验证或只读审查 | `@codex-copilot 修复 CSV 表头重复，补回归测试。` |
| `@codex-copilot-plan` | 开发前先写任务文件和验收步骤 | `@codex-copilot-plan 设计导入中断后的恢复流程。` |
| `@codex-copilot-handoff` | 整理下一轮需要的决策、证据和未完成项 | `@codex-copilot-handoff 把本次交接保存到项目，供下次使用。` |

在同一项目新对话中第一次使用任一入口时，Copilot 会只读检查有没有现成的交接文件或任务记录。只有一份时当作背景参考；有多份时先列路径，只有影响当前任务才请你选择。新任务始终以本轮要求为准。详见[首次使用时的交接检查](skill/codex-copilot/references/task-files.md#first-use-handoff-check)。

使用 `$` 的客户端仍可用 `$codex-copilot plan`、`$codex-copilot handoff` 和 `$codex-copilot resume`。只有主入口能自动触发，两个快捷入口都要手动选择。

## 工作原理

1. **判断大小。** 普通问答和小改动直接做。本地能改、能客观验收的是轻任务。动到多个文件或模块、改了对外接口或配置格式、要迁移数据，或有不止一种可行做法，就是重任务。L3 一律算重任务。
2. **写任务文件。** 规划在主线程完成。轻任务写 `plan.md`；重任务先写 `spec.md`，用户确认后冻结，再写 `plan.md`。这些文件只由主代理写入。
3. **派出代理。** `copilot_scout`（Luna High）只读探查；`copilot_terra_worker`（Terra High）一次做一个步骤；做完由一位独立审查者检查：默认为 `copilot_reviewer`（Sol High），按审查模型设置也可以换成 Astra 角色。
4. **最多修三轮。** 轻任务是一位写入者加一位审查者。重任务默认多一轮返工，即一次写入加一次复审。
5. **额度不够就停。** 每次派单前读 `status --json`，把档位看作够、紧、停。紧档只把计划里已批准的次数做完，不再开新重任务；停档不派任何代理。

审查模型是本地偏好：`codex-copilot set review-model auto|sol|astra`。`auto` 在 Pro 套餐用 Astra，其他套餐用 Sol。`status --json` 会直接给出该用哪组审查角色，流程不用自己推算。

## 命令速查

| 命令 | 作用 |
| --- | --- |
| `codex-copilot install [--dry-run] [--yes]` | 安装三个 Skill、五个代理角色、命令行工具和受管设置。预览会列出每项改动。 |
| `codex-copilot uninstall [--dry-run]` | 移除受管内容，并恢复 Copilot 改过的设置；你后来自己改过的不动。 |
| `codex-copilot doctor [--skip-quota] [--json]` | 检查安装、配置和额度（默认查）。`installation_state` 为 `complete`、`incomplete` 或 `skill-only`。 |
| `codex-copilot status [--json] [--refresh]` | 查看当前额度窗口和对应档位。`--refresh` 主动刷新一次。 |
| `codex-copilot set review-model [auto\|sol\|astra]` | 查看或修改审查模型偏好。 |

`codex-copilot --version` 显示产品版本。

```bash
codex-copilot doctor --skip-quota --json
codex-copilot status --json
codex-copilot set review-model auto
```

## 安装和升级

完整安装包含三个 Skill 入口、五个受管角色和命令行工具。复制模式不需要管理员权限。同一提交重复安装会提示没有变化。装完打开一个新聊天，让 Desktop 重新加载 Skill。

升级前，先结束或放弃仍在进行的 1.x 受管任务，2.0 无法继续它们。然后保存本地改动，在 `main` 分支运行 `git pull --ff-only`，再重复[安装和检查](#2-安装并检查)。

- `~/.codex-copilot/execution.sqlite3` 留在磁盘上，不再改动，也不再使用。
- `profile.json` 会自动迁移一次到 `settings.json`：`premium` → astra，`conservative` → sol，`balanced` → auto。旧文件保留。
- 退役的角色文件会移除；你改过的会保留并给出提示。
- 安装器不再管理 `features.multi_agent`；升级时这个键保持原样，卸载时才恢复 Copilot 改过的值，你后来改过的保留。
- 已删除的命令：`launch`、`default-model`、`profile`、`run`、`grant`、`model exec`、`measure`、`metrics`、`trace`、`release-check`。

安装方式：**复制模式**安装当前源码快照；**软链接模式**直接跟随工作区改动，仅用于可信仓库；**仅安装 Skill** 只装主入口，不带角色、命令行工具和设置：

```bash
npx skills add EricArcha/Codex-Copilot --skill codex-copilot -g --copy -y
```

## 设置和卸载

请保留 `~/.codex-copilot` 里的恢复记录。卸载前先预览。

```bash
codex-copilot uninstall --dry-run
codex-copilot uninstall
```

卸载会恢复 Copilot 改过的设置（含 1.x 遗留键），除非你后来自己改过（`service_tier` 始终不动）；你改过的文件会保留，并留下恢复清单。冲突处理、自定义路径和回滚见[安装、升级与排查](skill/codex-copilot/references/install.md)。

## 参与开发

参见[贡献指南](CONTRIBUTING.md)、[本地检查](AGENTS.md#verification)和[验证记录](docs/verification.md)。提交后推送到 `main`，核对远端提交和跨平台 CI 结果。

## 项目里程碑

| 日期 | 里程碑 | 主要变化 |
| --- | --- | --- |
| 2026-12-15 | [2.0.0](CHANGELOG.md#200---2026-12-15) | 以任务文件驱动流程，命令精简为 5 个、角色 5 个，额度按窗口时长分级，审查模型可选。 |
| 2026-12-14 | [1.5.0](CHANGELOG.md#150---2026-12-14) | 按项目维护重任务规格与计划，保护额度授权和审查结论，按实际工作流推荐 Persistent。 |
| 2026-12-14 | [交付与恢复](CHANGELOG.md#2026-12-14) | 优先完成当前验收，识别账号限制，支持有上限的恢复与 Persistent 建议。 |
| 2026-12-14 | [三个 Skill 入口](CHANGELOG.md#2026-12-14) | 可直接选择规划与交接，首次使用时自动查找项目交接记录。 |
| 2026-12-14 | [模型检查与任务恢复](CHANGELOG.md#2026-12-14) | Premium 支持 GPT-6.3 Astra，可单独授权工程返工，限制额度的窗口刷新后可继续原任务。 |
| 2026-12-13 | [验收证据与交接](CHANGELOG.md#2026-12-13) | 关联需求、实施和验收，并在交接时比较本地 Git 证据。 |
| 2026-12-04 | [审查恢复](CHANGELOG.md#2026-12-04) | 额度恢复后继续原任务已预留的审查，并可为待审候选启用项目内工具调用检查。 |
| 2026-12-04 | [规划和续跑](CHANGELOG.md#2026-12-04) | 用 `$codex-copilot plan <范围>` 起草 Plan + Spec，Desktop 长任务从下一项未通过的验收继续。 |
| 2026-12-03 | [Desktop 重任务返工](CHANGELOG.md#2026-12-03) | 开工时预留一轮返工，由原写入者和原审查者在同一 run 内完成。 |
| 2026-11-28 | [1.4.0 源码：Desktop 任务路由](CHANGELOG.md#140---2026-11-28) | 新 copy 安装自动触发，Terra 实现，重任务独立规划与终审。 |
| 2026-11-19 | [1.3.4 源码：升级交付](CHANGELOG.md#134---2026-11-19) | 覆盖合并、清理分支和本地同步，只在对应功能发生变更时提示重新加载。 |
| 2026-11-19 | [1.3.3 源码：桌面端模型确认](CHANGELOG.md#133---2026-11-19) | Desktop 聊天在安装后展示本次推荐，并单独确认是否应用。 |
| 2026-11-19 | [1.3.2 源码：单独确认默认模型](CHANGELOG.md#132---2026-11-19) | 安装完成后，先询问用户再更改新聊天的默认模型。 |
| 2026-11-19 | [1.3.1 源码：默认模型迁移](CHANGELOG.md#131---2026-11-19) | 安装器升级旧版 Sol 默认值，并修复并发额度查询的缓存写入。 |
| 2026-11-18 | [1.3.0 源码：GPT-6.2 路由](CHANGELOG.md#130---2026-11-18) | 更新 Sol/Astra 型号及分工，保留权限与预算限制。 |
| 2026-10-29 | [1.2.0 · Terra 路由](CHANGELOG.md#120---2026-10-29) | 按任务分工接入 Terra，新增有界 L1 worker，并与 Sol 共用写入锁。 |
| 2026-10-27 | [已安装启动器的设置控制](https://github.com/EricArcha/Codex-Copilot/commit/2a2366d) | 通过已安装的启动器，以事务方式修改隐式调用偏好。 |
| 2026-10-26 | [默认显式启动](https://github.com/EricArcha/Codex-Copilot/commit/ad61c51) | 安装时选择是否允许隐式调用，升级时保留本地选择。 |
| 2026-10-26 | [最终审查预算](https://github.com/EricArcha/Codex-Copilot/commit/aade150) | 每次运行默认只开一个最终审查会话，复查沿用原会话并计入累计预算。 |
| 2026-10-07 | [有界执行（1.1.0 源码）](https://github.com/EricArcha/Codex-Copilot/pull/8) | 持久化调用预算、收尾预留、有限授权，以及批量模型工作的证据门槛。 |
| 2026-10-05 | [安装诊断（1.0.1 源码）](https://github.com/EricArcha/Codex-Copilot/pull/7) | 保留服务档位偏好，分别诊断受管文件完整性、运行时可用性与额度读取失败。 |
| 2026-10-02 | [源码版本：1.0.0](CHANGELOG.md#100---2026-10-02) | 兼容承诺、升级验证与源码检查。 |
| 2026-10-02 | Windows 原生支持 | 跨平台安装、进程处理与 CI。 |
| 2026-09-30 | 常规路线升级 | 常规开发与审查迁移到 GPT-6.1 Sol。 |
| 2026-09-25 | 可选用量测量 | 主动开启的本地额度观测与 GPT-6 路由。 |
| 2026-09-16 | 引导式安装 | 受管安装的预览与确认流程。 |
| 2026-09-12 | 路由配置 | conservative、balanced、premium 三档路线。 |
| 2026-09-07 | 委派护栏 | 可执行委派检查与有界子代理工作。 |
| 2026-09-05 | 初始基础 | 配额感知编排、受管角色与安装。 |

版本详情见[变更记录](CHANGELOG.md)。
