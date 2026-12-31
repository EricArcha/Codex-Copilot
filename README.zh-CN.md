# Codex-Copilot

**先规划，再实现，按风险独立审查。** 一个给 Codex Desktop 用的小 Skill：把琐碎的活交给便宜的子代理，思考留给你。

[![CI](https://img.shields.io/github/actions/workflow/status/EricArcha/Codex-Copilot/tests.yml?branch=main&style=flat-square&label=CI)](https://github.com/EricArcha/Codex-Copilot/actions)
[![版本](https://img.shields.io/badge/version-3.0.3-blue?style=flat-square)](CHANGELOG.md)
[![Python](https://img.shields.io/badge/python-3.11%2B-3776AB?style=flat-square&logo=python&logoColor=white)](pyproject.toml)
[![Codex Desktop](https://img.shields.io/badge/Codex-Desktop-412991?style=flat-square)](https://openai.com/codex/)
[![零依赖](https://img.shields.io/badge/dependencies-0-3fb950?style=flat-square)](pyproject.toml)
[![许可证](https://img.shields.io/badge/license-MIT-f59e0b?style=flat-square)](LICENSE)
[![流程](https://img.shields.io/badge/flow-%E8%A7%84%E5%88%92%20%E2%86%92%20%E5%AE%9E%E7%8E%B0%20%E2%86%92%20%E5%AE%A1%E6%9F%A5-2563eb?style=flat-square)](#怎么工作)
[![English](https://img.shields.io/badge/Language-English-2563eb?style=flat-square)](README.md)

![地球夜景缓缓掠过，随后出现 Codex-Copilot 3.0 片名。](https://raw.githubusercontent.com/EricArcha/Codex-Copilot/main/videos/launch-3.0/flight-preview.gif)

## Codex-Copilot 3.0 · The Seat Beside You · 你身旁的副驾驶

告诉 Codex 你想做什么。Codex-Copilot 帮你规划步骤、留意额度、核对结果。

<p align="center">
  <a href="https://github.com/EricArcha/Codex-Copilot/raw/refs/heads/main/videos/launch-3.0/Codex-Copilot-3.0-The-Seat-Beside-You-1080p.mp4"><strong>▶ 观看 59 秒宣传片</strong></a><br>
  <sub>英文字幕 · 配乐 · 1080p MP4 · 41 MB</sub><br>
  <sub><a href="https://github.com/EricArcha/Codex-Copilot/raw/refs/heads/main/videos/fish-demo/codex-copilot.mp4">30 秒喂鱼演示</a> &nbsp;·&nbsp; <a href="https://github.com/EricArcha/Codex-Copilot/raw/refs/heads/main/videos/codex-copilot-demo/exports/codex-copilot-intro-web.mp4">原版 24 秒介绍</a></sub>
</p>

## 它能给你什么

- **先有计划，再动手。** 范围明确的小修复只写一份短计划。涉及设计取舍或高风险的改动，还要写规格并冻结已确认的决定。
- **一次只让一个人写代码。** 小修复默认由主对话完成，Luna 可以做调查。边界明确且能独立验证的开发可交给隔离的 Astra High，低风险重复工作可用 Terra High。需要工程独审时，由一位审查者对照冻结的快照检查整组改动。
- **每次派单前检查额度。** 额度紧张时省去可选调用。红档下，除符合条件的局部小修外，按任务申请一次授权。低于 10% 单独询问。遇到硬限制立即暂停。
- **进度留在你的仓库里。** 规格和计划都在 `.codex-copilot/tasks/`，新开对话也能接着做。

## 安装

**平台支持**　2.1.1 支持 macOS、Windows 和 Linux。后续版本仅面向 macOS 开发，暂停 Windows 和 Linux 的适配工作。详见[兼容性说明](docs/compatibility.md)。

需要 Python 3.11+ 和已用 ChatGPT 账号登录的 Codex CLI。已安装 Node.js 18+ 的用户可任选以下一条命令。

**npm 最新发布版**

```bash
npx codex-copilot@latest install
```

**GitHub `main` 分支**

想提前使用已合入 `main`、尚未发布到 npm 的更新，可直接从 GitHub 安装。两种方式也可能装到同一版本。

```bash
npx EricArcha/Codex-Copilot install
```

<details>
<summary>没有 Node.js？用 Git 安装</summary>

在没有 `Codex-Copilot` 子目录的位置运行以下命令。Windows 上把 `python3` 换成 `py -3`。

```bash
git clone --depth 1 --branch main https://github.com/EricArcha/Codex-Copilot.git && python3 Codex-Copilot/bin/codex-copilot.py install
```

</details>

安装器会先展示计划，等你确认后再复制文件。安装完成后不再依赖 npm 缓存或克隆目录。

装完检查一下，然后新开一个对话，Desktop 才会重新加载 Skill：

```bash
codex-copilot doctor --json
```

看到 `"ok": true` 和 `"installation_state": "complete"` 就成了。如果终端还找不到 `codex-copilot`，安装器会打印启动器的完整路径。它默认不改你的 `PATH`（仅 Windows 支持 `--add-to-path`），安装和升级不会写入 `config.toml`，旧版曾设置的值也会保留。

## 试一次

在 Codex Desktop 打开一个项目，新建对话，选 `codex-copilot`，直接说你要什么：

```text
codex-copilot 修一下导入 CSV 时表头重复会让列错位的问题，补一个回归测试。
```

如果 CSV 导入规则已明确列的顺序，恢复原有行为属于 L1。已经发布的版本出现回归，仍须独立审查。

## 三个入口

| 入口 | 用来做什么 | 例子 |
| --- | --- | --- |
| `codex-copilot` | 实现、诊断、验证或审查 | `codex-copilot 修复 CSV 表头重复，补回归测试。` |
| `codex-copilot-plan` | 只做规划，按需写规格 | `codex-copilot-plan 设计导入中断后的恢复流程。` |
| `codex-copilot-handoff` | 把决策和下一个未完成的检查交给下一轮对话 | `codex-copilot-handoff 把这次进度整理成交接。` |

Copilot 会对照你的原始要求检查计划和实际成果。例如，要求交付完整页面时，单个控件测试通过只能证明该控件可用。现有审查也会看能否用更简单的做法满足相同要求。

长任务中，如果换对话有益且能安全接续，Copilot 会建议交接。忽略建议时，已授权的工作照常推进。收尾时保留复验和回退所需的资料，任务完成不代表允许删除。

讨论复杂任务时，用 `codex-copilot-plan` 理清待定事项，制定或更新计划。
换对话前，用 `codex-copilot-handoff` 指定要接续的任务。在同一工作目录的新对话里说“继续”即可。直接点名任务或提出新目标时，以你的要求为准。

唯一的当前交接 `.codex-copilot/handoff.md` 只记录任务 ID。进度和下一项检查保存在对应计划中。首次主动交接时，原有旧版交接正文会移入任务归档。只要 `.codex-copilot/` 存在，就只在其中查找。不会扫描 `docs/`。
验收通过后，Copilot 归档整个任务目录。暂停任务继续保留。明确取消或被替代的任务另记原因，归档不代表验收通过。
首次检查只读，交接记录不授予执行权限。

## 常用命令

一共五个，是有意这么少的。

| 命令 | 作用 |
| --- | --- |
| `codex-copilot doctor` | 检查安装。Skill 找不到时先跑这个。用 `doctor --share --json` 输出精简的可分享摘要，不含诊断详情和额度信息。 |
| `codex-copilot status --json` | 实时读取当前账号，查看额度窗口、当前档位，以及谁来审查。 |
| `codex-copilot set review-model auto\|sol\|astra` | 默认 `auto` 在 Plus、Pro 系列和 Business（`business`）用 Astra，其他或未知套餐用 Sol。手动选择仅对当前账号生效，读写时需实时确认账号。旧全局设置保留但不再生效，请按账号重新设置。用 `auto` 清除当前账号的选择。 |
| `codex-copilot install` | 安装或升级。用 `npx codex-copilot@latest install` 运行，或在源码目录里运行。 |
| `codex-copilot uninstall` | 移除受管文件并恢复接管的原件，保留 Codex 全局设置。 |

## 怎么工作

| 开发等级 | 例子 | 怎么做、怎么验 |
| --- | --- | --- |
| L0 | 修正六份指南里的错字 | 直接核对文字，默认不用任务文件或子代理。 |
| L1 | 恢复安装后启动器对备用 Python 的支持 | 主对话写短计划、修复并验证启动。涉及关键启动路径，须独立审查。 |
| L2 | 重新定义 CSV 表头的有效条件和报错方式 | 冻结规格，再实现、跑集成和全量测试，最后独立审查。 |
| L3 | 修改安装回滚逻辑，保护并发编辑 | 还要验证失败和恢复路径，并使用终审角色。 |

局部 L1 修复没有触发独审条件时，主对话可以**零次调用子代理**。只要涉及共享逻辑、已发布版本回归、兼容性风险、关键启动或安装路径，或用户、仓库要求独审，就必须独审。主对话可修复一轮再交原审查者复审，合计最多两次调用。重复性 L1 工作可交给 Terra，用一次调用，含独审时共两次。L2/L3 最多四次，含原写入者和原审查者的一轮修复。同一步验收连续失败两次会暂停。

新计划通过标准工具归档时会核对必做步骤、目标和工程结论，需要独审时还核对候选树是否一致。检查只覆盖记录的一致性。旧计划沿用原格式。

**独立设计评审按需启用。** 由你明确要求，或在项目规则中指定节点。标准独审由一名评审者兼顾视觉和体验。单纯修改界面不会增加调用。工程审查保留独立的预算与结论，静态截图无法证明交互。

**双角色独审。** 例如，“核心流程交付前，请做双角色设计独审。”视觉和体验各用一个独立会话，共享原始证据，各自判断。主线程合并同因且修复方式相同的问题，保留分歧和阻塞项。当两方面风险都高时，Copilot 可以说明收益和新增调用，向你建议一次。未获批准就沿用原安排。

每个节点标准首审 1 次，双角色首审 2 次。只读审计到此为止。含修复时每位评审者最多在原会话复审一次。仅补一方证据可只续接该方，共同候选变化时双方都要复核受影响的范围。

未要求独审时，主线程按改动范围查看实际界面，小改只查受影响的部分。独审时，评审者自主选择风险状态，对照确认稿和用户目标检查呈现与操作效率。关键证据不足的部分保留待验。

**交付操作要分别获得授权。** 例如发布启动器修复时，在同一计划中追加发布检查。首次授予发布权限要单独核对授权对象和权限范围。修改代码里的信任机制属于 L3。详见[工作流程与调用上限](skill/codex-copilot/SKILL.md)。

## 小是有意的

- 主 Skill 和参考文档限 3,500 词，命令行源码限 3,000 行，纯标准库。两个上限都由 CI 把关，要调高必须写明理由。
- 同一时间只有一个写入者。授权与暂停条件见[额度规则](skill/codex-copilot/SKILL.md#2-read-quota)。
- 没有运行账本、没有常驻进程、不需要 API key。你的 ChatGPT 登录和仓库本身就是状态。

## 升级与卸载

如果升级时提示旧版遗留设置，安装后可在新的 Codex 对话中发送这句话。

```text
$codex-copilot 检查并恢复旧版遗留设置
```

Codex 会先检查并解释每项影响。你可以全部保留，或逐项确认要恢复的设置和目标值。只有单独确认后，Codex 才会修改所选项并验证结果。

**用过 2.9 之前的 Copilot？** 即使已升级到 3.0.1，也可以在 macOS 上查看安装预览，或升级后运行 `codex-copilot doctor`。旧版可能调整过并发上限、默认子代理模型、推理强度和快速模式。新版保留 `config.toml` 原样。

符合偏好的设置可以保留。想撤销某项改动时，可手动改回原值。只有标为 “previously unset”（原先未设置）的项，才建议通过删除该项恢复 Codex 默认行为。提示会隐藏原有字符串。历史记录不完整时，请先核对自己的记录。

3.0 将 `copilot_terra_worker` 更名为 `copilot_worker`。升级前先结束在途派单，升级后用新对话加载角色。详见[迁移说明](docs/compatibility.md)。

先结束或放弃正在跑的 1.x 受管任务——它们在 2.0 下无法继续。Copilot 自身偏好在第一次使用时自动迁移，退役的角色会被移除（你改过的文件保留），旧的 `~/.codex-copilot` 数据留在磁盘上。细节见[安装与排查](skill/codex-copilot/references/install.md)。

再运行一次 `npx codex-copilot@latest install`，或在更新后的源码目录运行 `python3 bin/codex-copilot.py install`。本版首次成功记录额度时会把本地额度库从 v0 事务迁移到 v2，逐项保留已知限制。旧版 2.0.0 无法读取 v2，请同步更新使用同一状态目录的副本。迁移失败时保留旧库，暂停派单并检查诊断，不要删除数据库。

仅需卸载时运行以下命令。

```bash
codex-copilot uninstall
```

## 里程碑

| 日期 | 版本 | 变化 |
| --- | --- | --- |
| 2027-01-01 | **3.0.3** | 升级提醒提供恢复指令，由 Codex 先解释、等确认，再按选择恢复并验证。 |
| 2027-01-01 | **3.0.2** | 升级和文本诊断时提醒旧版遗留设置，覆盖已升级到 3.0.1 的用户。 |
| 2026-12-31 | **3.0.1** | 跨页对照同类操作的视觉与反馈，工程审查追踪实际回调和受影响页面。 |
| 2026-12-28 | **3.0.0** | 开发写手使用独立上下文、明确选模并自行验证。升级前先结束在途派单。 |
| 2026-12-28 | **2.9.0** | 安装、升级和卸载不再写入 Codex 全局配置，现有设置保持原样。 |
| 2026-12-28 | **2.8.1** | 由用户决定 Codex 子代理并发上限。安装、升级和卸载均保留当前设置，任务调用预算不变。 |
| 2026-12-28 | **2.8.0** | 批量开发前先验高风险用户路径。支持长计划、显式跨工作树接续和归档前验收一致性检查。 |
| 2026-12-27 | **2.7.1** | 仅在清理本次任务的临时文件确有价值时，收尾提醒一次。移动或删除仍需另行授权。 |
| 2026-12-27 | **2.7.0** | 核对需求遗漏和多余设计，适时建议交接，保留复验资料。 |
| 2026-12-27 | **2.6.0** | 主动交接指定续接任务，任务结束后整目录归档。 |
| 2026-12-26 | **2.5.0** | 可选双角色设计独审，分别判断视觉品质与产品体验。 |
| 2026-12-26 | **2.4.1** | 按改动范围核对实际界面，强化设计独审的对标和缺证判断。 |
| 2026-12-25 | **2.4.0** | 支持按需独立设计评审，详细计划保留在任务文件中。 |
| 2026-12-24 | **2.3.1** | 规划本地提交节点，交接时说明未提交成果，支持首次提交前的审查快照。 |
| 2026-12-23 | **2.3.0** | 实时核验额度，按账号保存审查偏好。低额度授权仅限当前任务，Plus 和 Business 默认使用 Astra 审查。 |
| 2026-12-19 | **2.2.1** | 可分享诊断与本地隐私检查。 |
| 2026-12-19 | **2.2.0** | 精简 L1 计划，按风险独审，交付操作单独核验。 |
| 2026-12-15 | 2.1.1 | 安装后的 CLI 自动回退到合适的 Python；发布检查覆盖 npm 文件。 |
| 2026-12-15 | 2.1.0 | 一行 `npx codex-copilot@latest install` 安装；额度库 v2 分开保存重叠的限制。 |
| 2026-12-15 | 2.0.0 | 架构升级：任务文件取代运行账本。命令 18 → 5，角色 8 → 5，Skill 文字 1.2 万词 → 约 1,900 词，审查模型跟着你的套餐走。 |
| 2026-11-28 | 1.4.0 | Terra 接手日常实现；新安装默认自动调用。 |
| 2026-10-29 | 1.2.0 | 有界的 Terra 实现，与主代理共用一把写入锁。 |
| 2026-10-02 | 1.0.0 | 兼容承诺、引导式安装、原生 Windows 支持。 |
| 2026-09-05 | 0.1 | 首个版本：额度感知编排、受管角色、安装器。 |

更早的细节在[更新记录](CHANGELOG.md)。

## 参与开发

仓库规则见 [AGENTS.md](AGENTS.md)，提交要求见 [CONTRIBUTING.md](CONTRIBUTING.md)，实测过什么见 [docs/verification.md](docs/verification.md)。

## 许可证

[MIT](LICENSE)
