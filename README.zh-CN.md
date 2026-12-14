# Codex-Copilot

[![Codex Desktop](https://img.shields.io/badge/Codex-Desktop-412991?logo=openai&logoColor=white)](https://openai.com/codex/)
[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](pyproject.toml)
[![许可证](https://img.shields.io/badge/许可证-MIT-f59e0b)](LICENSE)
[![English](https://img.shields.io/badge/Language-English-2563eb)](README.md)

**在 Codex Desktop 里规划、实现和审查代码。** 小修复由一位作者负责。跨模块或高风险改动先明确需求和验收条件，再安排实现和独立审查。中途暂停时，保留原任务的进度、证据和调用次数。

[快速上手](#快速上手) · [三个入口](#在-desktop-里怎么用) · [更新记录](CHANGELOG.md) · [兼容性](docs/compatibility.md)

## 项目演示

<p align="center">
  <a href="https://github.com/EricArcha/Codex-Copilot/raw/refs/heads/main/videos/codex-copilot-demo/exports/codex-copilot-intro-web.mp4">
    <img src="videos/codex-copilot-demo/exports/codex-copilot-intro.gif" width="800" alt="Codex-Copilot 工作流：额度感知路由、有界委派与独立验证">
  </a>
</p>
<p align="center">
  <a href="https://github.com/EricArcha/Codex-Copilot/raw/refs/heads/main/videos/codex-copilot-demo/exports/codex-copilot-intro-web.mp4"><strong>播放有声版 · MP4</strong></a>
  &nbsp; · &nbsp;
  <a href="https://github.com/EricArcha/Codex-Copilot/raw/refs/heads/main/videos/codex-copilot-demo/exports/codex-copilot-intro-master.mp4">1080p · 60fps</a>
</p>
<p align="center"><sub>24 秒，演示如何分配任务并检查结果。GIF 预览无声。</sub></p>

## 快速上手

第一次用？先让 Copilot 为你熟悉的项目写一份计划。你可以先看它准备改什么、怎么验收，再决定是否开发。

### 1. 下载项目

准备 Git、Python 3.11+ 和 Codex Desktop。用 ChatGPT 账号登录 Codex CLI，确认终端运行 `codex --version` 能显示版本号（至少 0.147.0）。在终端或 PowerShell 中运行以下命令。已有仓库可以直接进入其目录，按下文的[升级说明](#安装和升级)操作。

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

看到 `"installation_state": "complete"` 就说明文件和设置已就位。再确认最外层的 `"ok": true`。若 `chatgpt_login` 未通过，运行 `codex login`，使用 ChatGPT 登录后重跑最后一行。其他问题见[安装排查指南](skill/codex-copilot/references/installation.md#identify-the-mode)。

### 3. 在自己的项目里试一次

回到 Codex Desktop，打开你想开发的项目，新建聊天。在 Skill 选择器里搜索并选择 `codex-copilot-plan`，试试这条消息。

```text
@codex-copilot-plan 帮我规划一个深色模式，列出要改的文件和验收步骤。先不改代码。
```

你会在聊天里看到一份计划和验收标准。确认方向后，再用主入口发出开发请求。找不到入口时，先检查安装结果，再试一次新聊天。必要时重新加载 Desktop。

## 在 Desktop 里怎么用

完整安装后，在 Desktop 的 Skill 选择器里搜索 `codex-copilot`。三个入口共用一套流程。

| 入口 | 适合的任务 | 示例 |
| --- | --- | --- |
| `@codex-copilot` | 开发、诊断、验证或只读审查 | `@codex-copilot 修复 CSV 表头重复，补回归测试。` |
| `@codex-copilot-plan` | 只做规划，写清规格和验收条件 | `@codex-copilot-plan 设计导入中断后的恢复流程。` |
| `@codex-copilot-handoff` | 整理下一轮需要的决策、证据和未完成项 | `@codex-copilot-handoff 把本次交接保存到项目，供下次自动读取。` |

**新对话不用先说“继续”。** 在同一项目新对话中第一次使用任一入口时，Copilot 会先[检查交接](skill/codex-copilot/references/context.md#first-use-in-a-project)。只找到一份时，读取相关背景并核对当前代码。多份时先列路径，只有影响当前任务才请你选择。新任务按本轮要求执行，旧记录不授予权限或调用次数。仅打开应用或空白聊天不会触发检查。

交接默认留在聊天中。想让新对话找到它，请明确要求保存。支持项目根目录的 `handoff.md`、`.codex-copilot/handoff.md` 和 `.codex-copilot/tasks/<task-id>/handoff.md`，也识别大写文件名 `HANDOFF.md`。保存前请注意项目的 Git 可见性。

仍可用 `@codex-copilot plan`、`@codex-copilot handoff` 和 `@codex-copilot resume`。在使用 `$` 的客户端保留原写法，例如 `$codex-copilot plan`、`$codex-copilot handoff` 和 `$codex-copilot resume`。只有主入口跟随自动调用偏好，首次复制安装默认开启。两个快捷入口始终显式选择。普通问答和符合条件的微调不查额度、不建立任务。

## 工作原理

Copilot 先判断改动范围和风险。普通问答和符合条件的微调可以直接完成。需要派单时，它会检查模型和额度，指定一位写入者并为必要的独立审查预留次数。重任务先把需求、实现步骤和验收条件对应起来。遇到阻塞时，按[任务恢复说明](#中途卡住了怎么办)核对原进度和剩余次数。

多阶段开发会保留全部已确认需求，先完成当前候选的第一项待验收操作。构建通过但审查有发现，仍算待修。锁屏时需要真实交互的部分保留待验。

**什么时候考虑 Persistent？** 跨模块迁移有多段可连续验证的工作时，可以考虑开启。单点高风险修复通常用普通模式配合独立审查即可。Copilot 会核对余量和可用能力，由你决定是否开启。Plus、Pro 和组织套餐都按实际返回的窗口与限制判断。换套餐不会自动增加任务次数或修改本地偏好。[查看建议规则](skill/codex-copilot/references/routing.md#persistent-in-desktop)。

## 安装和升级

完整安装包含三个 Skill 入口、8 个受管角色和命令行工具。准备 Python 3.11+、PATH 中可用的 Codex CLI 0.147.0+，并使用 ChatGPT 登录。Terra 需要 CLI 0.159.0+ 和账号访问权限。每条路线还会检查实际可用的模型和推理强度。

升级时先保存本地改动。在干净的 `main` 分支运行 `git pull --ff-only`，然后重复[安装和检查](#2-安装并检查)。如果 Git 无法快进，先检查分支差异，保留你的改动。

如果终端找不到 `codex-copilot`，请使用安装时显示的完整路径。Windows 支持 `py -3` 或 `python`，可通过 `--add-to-path` 更新用户 PATH。安装器默认保留原 PATH。

- **复制模式**安装当前源码快照。更新源码后再执行一次预览和安装。升级会保留已记录的自动调用偏好，旧安装没有记录时默认关闭。
- **软链接模式**直接跟随工作区文件，包括尚未提交的编辑。仅对可信仓库使用 `install --mode symlink --implicit-invocation off`。Desktop 可能拒绝链接形式的角色文件。安装器提示角色或调用设置变化时，重载后再验证相关功能。
- **仅安装 Skill** 适合先试用指令。下面的命令只安装主入口说明，不添加受管角色、CLI 和设置，也没有可执行的额度与派单检查。

```bash
npx skills add EricArcha/Codex-Copilot --skill codex-copilot -g --copy -y
```

## 终端命令速查

### 检查安装、模型和额度

| 命令 | 看什么 |
| --- | --- |
| `codex-copilot --version` | 对照仓库 `VERSION`。用 `git rev-parse --short HEAD` 区分同一版本下的不同源码提交。 |
| `codex-copilot doctor --skip-quota --json` | 不查额度，检查安装状态 `installation_state`、自动调用 `implicit_invocation`、CLI 路径 `codex_runtime` 和模型目录 `model_catalog`。 |
| `codex --version` 和 `codex debug models` | 查看终端 CLI 版本与推理强度。Desktop 自带客户端和已加载角色需单独确认。 |
| `codex-copilot status --json` | 查看账号返回的额度窗口、当前档位和测量开关。 |
| `codex-copilot status --refresh --json` | 主动刷新一次，实时结果应显示 `source=app-server`。避免轮询。 |
| `codex-copilot doctor --json` | 同时检查安装和额度。 |

`complete` 表示受管文件和设置完整。`model_catalog.roles` 里的 `listed` 表示 PATH 中的 CLI 是否列出了该模型和强度，无法读取时为 `null`。`installed_match` 检查本机角色文件是否符合当前策略。若 `listed=true` 但 `installed_match=false`，先检查角色文件和安装版本。若与 Desktop 不一致，分别核对实际运行任务的客户端。缺少指定组合时，相关派单会在扣减次数前停止。参见[额度排障](skill/codex-copilot/references/quota.md)。

### 选择路由和调用方式

| 命令 | 作用 |
| --- | --- |
| `codex-copilot profile list` · `codex-copilot profile show` | 列出可选配置或查看当前配置。 |
| `codex-copilot profile set balanced` | 保存本地路由偏好，还可选 `conservative` 和 `premium`。 |
| `codex-copilot launch --level critical --profile premium --dry-run` | 按当前额度预览 CLI 选型。任务可选 `routine`、`complex`、`critical`。 |
| `codex-copilot default-model --json` | 预览新对话的默认模型建议。 |
| `codex-copilot default-model --apply-plan <token> --json` | 单独确认后应用对应的预览方案。 |
| `codex-copilot install --implicit-invocation off` | 改成只显式调用。复制模式下用 `on` 恢复自动调用。 |

按[路由规则](skill/codex-copilot/references/routing.md)，Luna High 负责只读探索，Terra 6.1 High 负责范围清楚的实现，Sol 6.2 High 负责独立规划和常规审查。日常工作和固定的数据处理模型使用 Sol 6.2 Medium。Premium 在绿区的 L3 任务推荐主模型 Astra 6.3 Medium，终审用 Astra 6.3 High。这些建议不会更改当前对话的模型。

### 查任务进度和调用记录

将 `<uuid>` 替换为已有任务 ID。`status` 查账号额度，`run status` 读本地任务进度。

```text
codex-copilot run status --run-id <uuid> --json
codex-copilot trace --run <uuid> --json
codex-copilot metrics --days 30 --json
codex-copilot measure status
```

省略 `--run` 时，`codex-copilot trace` 显示最近保留的派单记录。`codex-copilot measure on` 开启本地额度观测，默认关闭。`codex-copilot measure off` 停止记录并保留历史。百分比可能包含并行活动，不能据此计算单次任务的精确费用。指标不保存提示词、代码、原始项目路径、密钥或命令输出。参见[测量与对比](skill/codex-copilot/references/metrics.md)。

## 中途卡住了怎么办

也可以在原 Desktop 对话里显式输入 `$codex-copilot resume`。核对任务 ID、待验收的代码和已有回执后再继续。下表和命令模板供维护者在原对话内操作。每个新任务使用独立的标准 UUID。

两条[可选恢复路线](skill/codex-copilot/references/execution.md#optional-recovery-contracts)都需要绿区和开工前明确授权。重任务 Terra 可用 `--pre-review-recovery`，在确认没有产生候选的失败恢复和工程修复之间共用一次机会（3/6）。L1 可用 `--light-review-rework`，为原作者修复、原审查者复审各预留一次（2/4）。既有任务上限不变。原重任务选项如下。

| 重任务获准范围 | 常规 / 最多子代理调用 | 创建时的选项 |
| --- | --- | --- |
| Terra 编写，含一次审后返工 | 3 / 5 | `--review-rework terra` |
| Terra 另有一次审前工程修复 | 3 / 6 | `--review-rework terra --engineering-rework` |
| 主代理编写，含一次审后返工 | 2 / 3 | `--review-rework parent` |
| 主代理另有一次审前工程修复 | 2 / 3 | `--review-rework parent --engineering-rework` |

最后一个名额留给审查。主代理自己修改代码不占子代理次数。以下六次上限的示例只在用户已授权且额度为绿区时使用。

```text
codex-copilot run begin --run-id <uuid> --task-level L3 --profile balanced --workflow heavy --review-rework terra --engineering-rework --normal-calls 3 --worst-calls 6 --call-limit 6 --reserve-calls 1
```

- **首次审查前测试失败**时，用 `codex-copilot run verify --run-id <uuid> --engineering failed` 记录结果。已单独授权的任务可以让原作者修复一次，重新测试通过后才记录 `--engineering passed`。再次失败就保留检查点。
- **额度恢复**时，先区分 `current_band`（最近观测）、`effective_band`（历史最严格档位）和 `route_band`（当前可用路线）。下一步的正常检查需要实时证据，确认限制额度的窗口已到期，重置时间也已向后推进。周额度仍可能受限，已用次数不会退回。
- **任务已暂停**时，重复原来的 `run begin` 命令，追加 `--resume-consumed <已用次数>`。原任务用满次数后，恢复也不会增加名额。保留原模型、会话和授权范围。

<details>
<summary>维护者常用的进度与验收命令</summary>

每条命令都需要对应的实际证据。按任务当前阶段选用。

| 何时使用 | 命令 |
| --- | --- |
| 已收到并接受独立规划 | `codex-copilot run accept-plan --run-id <uuid> --evidence-id <evidence-uuid>` |
| 已选定主代理编写，准备动手 | `codex-copilot run authorize-write --run-id <uuid>` |
| 工程检查全部通过 | `codex-copilot run verify --run-id <uuid> --engineering passed` |
| 原审查者完成审查并提出问题 | `codex-copilot run verify --run-id <uuid> --review failed` |
| 已收到独立审查通过的结论 | `codex-copilot run verify --run-id <uuid> --review passed` |
| 保存暂停状态 | `codex-copilot run close --run-id <uuid> --outcome paused` |
| 全部验收条件满足 | `codex-copilot run close --run-id <uuid> --outcome completed` |

</details>

用 `codex-copilot run --help` 查看完整参数。[执行指南](skill/codex-copilot/references/execution.md)涵盖接受规划、主代理写入授权、审查回执、结束任务、有限授权，以及独立的 `model exec` 批处理。

## 设置和卸载

安装器开启多代理功能，将并发上限设为 3，子代理默认使用 Luna High，关闭快速模式，保留原有服务档位。请保留 `~/.codex-copilot` 里的恢复记录。卸载前先预览。

```bash
codex-copilot uninstall --dry-run
codex-copilot uninstall
```

卸载会恢复仍由安装器管理的设置，保留已改动的文件、备份和测量历史。启动器丢失时可用前文的源码启动器执行卸载。冲突处理、自定义路径和回滚见[安装恢复指南](skill/codex-copilot/references/installation.md)。

## 参与开发

参见[贡献指南](CONTRIBUTING.md)、[本地检查](AGENTS.md#verification)和[验证记录](docs/verification.md)。提交后推送到 `main`，核对远端提交和跨平台 CI 结果。

## 项目里程碑

| 日期 | 里程碑 | 主要变化 |
| --- | --- | --- |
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
