# Codex-Copilot

[![Codex Desktop](https://img.shields.io/badge/Codex-Desktop-412991?logo=openai&logoColor=white)](https://openai.com/codex/)
[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](pyproject.toml)
[![许可证](https://img.shields.io/badge/许可证-MIT-f59e0b)](LICENSE)
[![English](https://img.shields.io/badge/Language-English-2563eb)](README.md)

**给大任务准备的一位友好空管。** 它帮助 Codex 判断：什么时候该请子代理、什么时候该专注自己做，以及该为最终验证留下多少 token。

> 面向 Windows、macOS 和 Linux 上的 **Codex Desktop**。要求 Python 3.11+、Codex CLI 0.147.0+。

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
<p align="center"><sub>24 秒，从任务请求走到有证据的交付。GIF 预览无声。</sub></p>

## 当前源码版本 1.4.0

源码 1.4.0 在读取额度前先分级，明确的小修复默认派 Terra，重任务保留独立规划和终审。已发布版本与标签见 [GitHub Releases](https://github.com/EricArcha/Codex-Copilot/releases)。

Codex-Copilot 1.0.0 建立了安装、CLI/JSON 兼容性及发布边界。GitHub Release 已撤回，源码版本和标签保留。参见[变更记录](CHANGELOG.md)、[兼容承诺](docs/compatibility.md)、[发布规则](docs/releasing.md)和[贡献入口](CONTRIBUTING.md)。

**Terra High** 实现有明确边界的改动，**Luna High** 做定向只读排查，**Sol High** 负责独立规划与审查，**Astra High** 用于显式选择 Premium 的 L3 终审。Terra 要求 Codex CLI 0.159.0+ 和账户模型权限。当前聊天的模型和 effort 由用户在 Desktop 选择。

例如，使用 `$codex-copilot handoff` 记录决策和下一项未完成的验收，再在原对话和原 run 中使用 `$codex-copilot resume`，核对候选版本和授权后继续。新对话只接收上下文；默认记录在聊天中，按要求才写项目 Markdown。参见[交接与 Git 证据指南](skill/codex-copilot/references/context.md#explicit-handoff-and-project-records)。

## 项目里程碑

按时间倒序列出，源码版本与正式发布分别标明；0.1.x 是历史源码版本，并非带标签的 GitHub 正式发布。

| 日期 | 里程碑 | 主要变化 |
| --- | --- | --- |
| 2026-12-13 | [源码更新：验收证据与交接](CHANGELOG.md#unreleased) | 关联需求、实施和验收，并在交接时比较本地 Git 证据。 |
| 2026-12-04 | [源码候选：审查恢复](CHANGELOG.md#unreleased) | 额度恢复后继续原任务已预留的审查，并可为待审候选启用项目内工具调用检查。 |
| 2026-12-04 | [源码更新：规划和续跑](CHANGELOG.md#unreleased) | 用 `$codex-copilot plan <范围>` 起草 Plan + Spec，Desktop 长任务从下一项未通过的验收继续。 |
| 2026-12-03 | [源码候选：Desktop 重任务返工](CHANGELOG.md#unreleased) | 开工时预留一轮返工，由原写入者和原审查者在同一 run 内完成。 |
| 2026-11-28 | [1.4.0 源码：Desktop 任务路由](CHANGELOG.md#140---2026-11-28) | 新 copy 安装自动触发，Terra 实现，重任务独立规划与终审。 |
| 2026-11-19 | [1.3.4 源码：升级交付](CHANGELOG.md#134---2026-11-19) | 覆盖合并、清理分支和本地同步，只在对应功能发生变更时提示重新加载。 |
| 2026-11-19 | [1.3.3 源码：桌面端模型确认](CHANGELOG.md#133---2026-11-19) | Desktop 聊天在安装后展示本次推荐，并单独确认是否应用。 |
| 2026-11-19 | [1.3.2 源码：单独确认默认模型](CHANGELOG.md#132---2026-11-19) | 安装完成后，先询问用户再更改新聊天的默认模型。 |
| 2026-11-19 | [1.3.1 源码：默认模型迁移](CHANGELOG.md#131---2026-11-19) | 安装器升级旧版 Sol 默认值，并修复并发额度查询的缓存写入。 |
| 2026-11-18 | [1.3.0 源码：GPT-6.2 路由](CHANGELOG.md#130---2026-11-18) | 更新 Sol/Astra 型号及分工，保留权限与预算限制；尚未正式发布。 |
| 2026-10-29 | [1.2.0 正式发布：Terra 路由](https://github.com/EricArcha/Codex-Copilot/releases/tag/v1.2.0) | 按任务分工接入 Terra，新增有界 L1 worker，并与 Sol 共用写入锁。 |
| 2026-10-27 | [已安装启动器的设置控制](https://github.com/EricArcha/Codex-Copilot/commit/2a2366d) | 通过已安装的启动器，以事务方式修改隐式调用偏好。 |
| 2026-10-26 | [默认显式启动](https://github.com/EricArcha/Codex-Copilot/commit/ad61c51) | 安装时选择是否允许隐式调用，升级时保留本地选择。 |
| 2026-10-26 | [最终审查预算](https://github.com/EricArcha/Codex-Copilot/commit/aade150) | 每次运行默认只开一个最终审查会话，复查沿用原会话并计入累计预算。 |
| 2026-10-07 | [有界执行（1.1.0 源码）](https://github.com/EricArcha/Codex-Copilot/pull/8) | 持久化调用预算、收尾预留、有限授权，以及批量模型工作的证据门槛。 |
| 2026-10-05 | [安装诊断（1.0.1 源码）](https://github.com/EricArcha/Codex-Copilot/pull/7) | 保留服务档位偏好，分别诊断受管文件完整性、运行时可用性与额度读取失败。 |
| 2026-10-02 | [源码版本：1.0.0](https://github.com/EricArcha/Codex-Copilot/tree/v1.0.0) | 兼容承诺、升级验证与发布边界。 |
| 2026-10-02 | Windows 原生支持 | 跨平台安装、进程处理与 CI。 |
| 2026-09-30 | 常规路线升级 | 常规开发与审查迁移到 GPT-6.1 Sol。 |
| 2026-09-25 | 可选用量测量 | 主动开启的本地额度观测与 GPT-6 路由。 |
| 2026-09-16 | 引导式安装 | 受管安装的预览与确认流程。 |
| 2026-09-12 | 路由配置 | conservative、balanced、premium 三档路线。 |
| 2026-09-07 | 委派护栏 | 可执行委派检查与有界子代理工作。 |
| 2026-09-05 | 初始基础 | 配额感知编排、受管角色与安装。 |

版本详情见[变更记录](CHANGELOG.md)。

## 30 秒开始

想先试试、又不想改任何设置？只安装 Skill 指令即可：

```bash
npx skills add EricArcha/Codex-Copilot --skill codex-copilot -g --copy -y
```

然后直接对 Codex 说：

```text
$codex-copilot 帮我把这个功能从头做到验证完成。
```

就这样。不会新增 agents、CLI 文件，也不会修改 Codex 设置。

Skill-only 提供工作流指引。CLI 的真实额度查询、受管角色和可执行委派门禁需要下面的完整安装。

## 想开启完整驾驶舱？

新 copy 安装默认开启自动触发。普通问答和符合条件的微改在读额度或创建运行记录前退出。可用 `$codex-copilot` 显式启动，也可用 `codex-copilot install --implicit-invocation on|off` 切换。升级保留已记录的选择。无记录的旧安装和 symlink 安装默认显式调用。用 `codex-copilot doctor --json` 查看当前设置。

完整安装是可选的：它会加入八个自定义 agents、`codex-copilot` 命令，以及少量多代理所需的 Codex 受管设置。默认 copy 模式无需管理员权限。macOS/Linux 使用：

```bash
git clone --branch v1.2.0 https://github.com/EricArcha/Codex-Copilot.git
cd Codex-Copilot
./bin/codex-copilot install --dry-run  # 先看看会发生什么
./bin/codex-copilot install            # 在终端确认后安装
```

Windows PowerShell 使用：

```powershell
git clone --branch v1.2.0 https://github.com/EricArcha/Codex-Copilot.git
cd Codex-Copilot
.\bin\codex-copilot.cmd install --dry-run
.\bin\codex-copilot.cmd install
& "$HOME\.local\bin\codex-copilot.cmd" doctor --json
```

Windows 启动器动态发现 `py -3` 或 `python`，不嵌入特定版本的解释器目录；请保留可用的 Python 3.11+。Codex 通过 PATH 发现，支持原生可执行文件或具有 Node 及相邻 JS 入口的标准 npm 包装器。包含 shell 特殊字符的参数须按当前 shell 规则引用。

默认安装不修改 PATH。可以使用展示的启动器完整路径，或执行 `$env:PATH = "$HOME\.local\bin;$env:PATH"`，仅对当前 PowerShell 会话生效。要持久管理 **Windows 用户 PATH**，在预览和安装命令中都加 `--add-to-path`，之后新开终端；不会修改系统 PATH。macOS/Linux 请自行配置 shell PATH。

安装器优先沿用已有的 `$CODEX_HOME/skills/codex-copilot`，否则默认安装到 `~/.agents/skills`。只有与当前源码或已知发行版本内容一致的 Skill 才能备份后接管。未知文件、被修改的受管文件和重复注册会阻止安装；请备份并解决冲突。可通过 `CODEX_COPILOT_SKILLS_HOME`、`CODEX_COPILOT_BIN_DIR`、`CODEX_COPILOT_SHARE_DIR`、`CODEX_COPILOT_STATE_DIR` 分别覆盖目录；`CODEX_HOME` 指定 Codex 配置位置。支持自定义运行时位置。变更配置目录、Skill 注册目录或已持久管理 PATH 的 bin 目录前，须先卸载；迁移注册前还需处理卸载所恢复的原始 Skill。

安装器会在改动前展示每个文件动作和受管设置。脚本或 CI 中，请先审阅 dry-run，再加 `--yes` 确认。

<details>
<summary>会改哪些 Codex 设置？</summary>

- 开启多代理能力
- 最多同时运行 3 个子代理任务
- 设置受管默认子代理（`gpt-6-luna`、High 推理）
- Desktop 聊天在安装结束后展示本次推荐，并单独确认是否将它应用于新聊天。交互式终端也提供这个选择。
- 保留用户的 service_tier 偏好；托管策略继续关闭 fast mode

安装前的值会被记录，用于安全恢复。
</details>

## 它在做什么？

```text
理解任务 → 选最小但有用的小队 → 守住 token 预算 → 独立验证 → 带着证据交付
```

Codex-Copilot 有一点固执：它宁愿把一个改动扎实地做完，也不愿让一群 agents 为了小事四处乱跑。

## 安全删除

要卸载完整工作流，请运行：

```bash
codex-copilot uninstall
```

先运行 `uninstall --dry-run` 预览。卸载删除未修改的受管产物；设置仍等于安装值时才恢复。接管前的 Skill 会从备份恢复。被用户修改的文件会保留，并留下恢复清单；解决后从源码目录再次卸载。备份与测量记录不会被清除。

**手动删除 `~/.agents/skills/codex-copilot` 只会移除 Skill，不会还原 Codex 设置。** 请运行 `codex-copilot uninstall`。如果这个命令也没有了，重新 clone 本仓库后运行：

```bash
./bin/codex-copilot uninstall
```

Windows 对应命令为 `.\bin\codex-copilot.cmd uninstall`。升级时更新源码 checkout，再使用对应平台的 `install --dry-run` 和 `install`；原始设置恢复记录会保留。安装和卸载通过唯一备份、暂存与回滚处理捕获到的错误；文件锁也可能阻碍回滚，此时保留报告的备份目录，根据 `recovery.json` 恢复。进程被强制中断时可能需要手动恢复。

恢复完成前请保留 `~/.codex-copilot`——里面有逐项安全还原所需的记录。

`doctor --json` 明确区分 `skill-only`、`complete`、`incomplete`。它验证配置与文件；agent 配置存在不等于模型运行权限已验证。额度查询失败时只允许复用 TTL 内最近成功的缓存，否则使用 `unknown` 路线。管道读取具有超时和子进程清理。更多引导见 [安装与恢复 reference](skill/codex-copilot/references/installation.md)。

## 常用命令

```bash
codex-copilot doctor       # 都准备好了吗？
codex-copilot status       # 额度还剩多少？
codex-copilot profile show # 当前使用哪种路由风格？
codex-copilot measure status # 可选额度测量是否开启？
codex-copilot measure on     # 主动开启任务级测量
codex-copilot measure off    # 停止新的自动测量
```

额度测量默认关闭。新安装和升级时，安装器会提示一次性开启命令；开启一次后，本地设置会持续生效。开启后，Skill 会简短提示正在记录，复用开始阶段的额度检查，完成时最多额外读取一次；关闭后历史记录仍保留。额度百分比只是观测值，并非精确账单或已证明的节省。Codex-Copilot 不会兑换用量重置额度。本地只保存私密的路由摘要：不记录提示词、代码、命令输出或原始项目路径。

## 贡献者

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

PowerShell 先设置 `$env:PYTHONPATH = 'src'`，再执行 `python -m unittest discover -s tests -v`。还需按 [AGENTS.md](AGENTS.md) 运行 Skill Creator 的 `quick_validate.py`。产品运行时仅依赖标准库；PyYAML 只用于外部 Skill 验证器。CI 覆盖三平台的 Python 3.11–3.14。符号链接测试按真实能力处理，普通 Windows 用户的 copy 安装仍完整验证。

维护者的合并或直推流程见 [贡献指南](CONTRIBUTING.md)。本地结果和 CI 链接见 [验收记录](docs/verification.md)。


## 安装验收与升级

已有源码目录先保留本地改动，再选择要安装的发行标签或已审查的源码版本。先预览，再安装。安装器提示需要重新加载 Desktop 时，重启应用并新开聊天验证受影响的功能。核对 `codex-copilot --version` 与所选源码的 `VERSION` 一致，且 `doctor --json` 报告 `complete`。启动器不在 PATH 时使用安装器展示的完整路径。

`status --refresh --json` 应返回真实窗口且 source=app-server。安装完整不代表额度或模型权限已验证。权限或状态初始化失败时，按[额度访问](skill/codex-copilot/references/quota.md)对必要命令申请宿主受控执行；unknown 只用于临时降级，Desktop 百分比不能代替可执行门禁。缓存写入警告保留真实观测，但写 trace 前仍需解决状态目录访问。

各平台升级、冲突和恢复步骤见[安装 reference](skill/codex-copilot/references/installation.md)。

## 有界执行（1.1.0）

运行采用明确的总调用预算、收尾预留和有限路由授权。原生代理续轮与模型评估调用共享持久化授权状态；统计日志和可选测量不授权执行。批量生成需通过离线预检、真实烟测和成对评分门槛。参见[执行指南](skill/codex-copilot/references/execution.md)及[兼容契约](docs/compatibility.md)。`release-check --json` 检查项目级提交身份；Desktop 主会话和精确账户成本不属于硬控制范围。
