# ThreadBaton（接棒）

**换个会话，接着干。**

ThreadBaton 帮助编程助手在长任务中交接上下文，让新会话知道用户最新的要求、哪些工作已经验证、还有什么正在运行，以及下一步该做什么。

默认目标是在同一主会话完成两次上下文压缩后，趁第三次压缩前还有余量，把未完成的任务交给全新会话。新会话先核对项目事实，再继续工作。用户随时可以暂停、取消或改目标。

项目目录使用 `threadbaton`，计划中的仓库、Python 包、命令行工具和 Skill 也统一使用这个名称。英文功能描述为 *Context Handoff for Coding Agents*。

**Codex 已在三组隔离长任务中连续自动压缩两次，并在第三次压缩前自动接棒。** 新会话先只读核对，再接手修复，6 项测试全部通过。另一次实测中，服务和控制器退出后，新进程找回原会话。写入后失联时，程序停下等待核查，未重复执行。该功能仅在指定版本的独立测试脚本中启用。日常项目仍由用户手动接手，Claude Code 已验证压缩计数、跨回调稳定 ID 和能力门控入口。

## 在自己的 Codex 桌面项目试用

[下载 macOS 项目级 Skill 预览包](dist/ThreadBaton-0.3.0-preview.7-macOS.zip) · [安装与首次交接](packaging/macos/先读我.txt) · [模式说明](docs/MODES.md) · [项目管理](docs/PROJECT.md)

解压后双击「安装.command」，选择一个项目根目录。在 Codex 中打开该项目，发送 `$threadbaton 自检`。准备换聊天时发送 `$threadbaton 准备交接`。把生成的完整区块粘贴到同一工作目录的新聊天。先核对，再授权。试用包没有后台监测和自动切换功能。项目中会增加两个文件，无需修改全局设置。

## 开发者离线演练

在本目录运行以下命令。演练使用 Python 3 标准库和 Git，在临时目录创建虚构项目。

```sh
python3 -B scripts/drill.py simulate
```

想看压缩计数和提醒如何工作，可运行以下回放。第 10 行准备草稿，第 13 行首次达到 75% 并提醒。详见[本地提醒用法](docs/MONITOR.md)。

```sh
python3 -B -m threadbaton replay examples/ch02.jsonl
```

想验证自动接棒、暂停和异常恢复，可运行以下模拟。它不调用模型，也不会创建真实会话。

```sh
python3 -B scripts/relay_demo.py
```

查看项目模式和 Codex CLI MVP 状态：

```sh
python3 -B scripts/codex_mvp.py status --root .
```

配置为 Codex CLI 自动模式后，可运行受控隔离演练：

```sh
python3 -B scripts/codex_mvp.py automatic --root . --natural
```

这个入口只运行一次性隔离演练，不会修改当前项目工作树。

想由另一个助手接手时，运行 `python3 -B scripts/drill.py prepare`。它会打印一段带路径的提示词。手动开一个无旧历史的 Codex 会话，只给它本轮的 `round` 目录和提示词。等待首次只读答复，再按[隔离演练说明](docs/DRILL.md)核对。没有 Git 可用 `prepare --no-git`。

在自己的项目使用时，向助手提供 [SKILL.md](skills/threadbaton/SKILL.md)，按[接手提示词](templates/RESUME.md)分步移交。真实交接记录放在项目外。演练脚本仅处理虚构案例。

## 从这里开始

| 你想做什么 | 打开 |
| --- | --- |
| 创建项目后，给新会话下达第一条开发任务 | [启动提示词](START.md) |
| 理解目标、默认策略、风险和实施顺序 | [实施方案](docs/PLAN.md) |
| 核对 Codex 与 Claude Code 的接入条件 | [平台接入与官方资料](docs/PLATFORMS.md) |
| 复核真实客户端压缩和用量 | [隔离演练](docs/LIVE.md) · [CH-03 报告](docs/evidence/CH-03.md) |
| 核对停写、接手、异常恢复和占用率算法 | [CH-04 结果与复现](docs/evidence/CH-04.md) · [脱敏时间线](docs/evidence/ch04-codex.jsonl) |
| 验证中断后找回原会话、比较接棒开销 | [恢复实测](docs/evidence/CH-04-RECOVERY.md) · [首轮对照及失败样本](docs/evidence/CH-05.md) |
| 在干净目录离线试用 | [本地安装、停用及卸载](docs/LOCAL.md) |
| 判断各阶段是否完成 | [验收清单](docs/ACCEPTANCE.md) |
| 找到当前进度、问题与测试证据 | [进度表](docs/PROGRESS.md) · [独立接手](docs/evidence/CH-01-CODEX.md) · [本地提醒](docs/evidence/CH-02.md) |
| 选择 Agent、界面和交接模式 | [模式说明](docs/MODES.md) · [示例配置](examples/threadbaton.json) |
| 把通用交接规则带到自己的项目 | [独立 Skill](skills/threadbaton/SKILL.md) · [通用规则](templates/RULES.md) |
| 手动做一次交接 | [空白模板](templates/HANDOFF.template.md) · [完整虚构案例](examples/HANDOFF.example.md) |
| 回看最初的讨论稿 | [v0.1 设计草案](references/threadbaton-v0.1.zip)（仅调整包名和解压目录） |

## 一分钟理解流程

| 时机 | 期望行为 |
| --- | --- |
| 开发有重要进展或用户纠正了要求 | 更新已验证的事实和下一步 |
| 第一次压缩完成 | 计一次，继续工作 |
| 第二次压缩完成 | 计两次，立即准备交接草稿，丢弃压缩前的旧用量读数 |
| 压缩后收到有效新读数，当前窗口用量达到 75% | 若任务仍需继续，进入交接。大输出可能提前触发 |
| 新会话准备就绪 | 只读核对，再转交写入权。同一时刻只有一方能改项目 |
| 平台缺少所需能力 | 明确提示缺少的能力，给出可复制的接手说明，不虚报自动续接 |

**两次和 75% 都是待验证的起始值。** 只有平台能及时报告状态、提供足够余量并安全交接时，才可能守住第三次压缩前的目标。未证明这些阈值能普遍降低幻觉率。

## 当前验收目标

首轮对照中，两组都修复了问题。小窗口演练也出现过直接越过预警区间的情况。下一步扩大任务样本，验证默认大窗口的表现，以及只写入一部分时怎样安全核查。

分享时建议从本页、方案、模板和虚构案例开始。真实交接记录、运行状态、个人路径和日志只留本机。是否公开发布及采用什么许可证由项目所有者决定。

桌面端当前支持显式启用的 app-server-backed MVP。用户可以直接用 `python3 -B scripts/threadbaton_mode.py set --root . --mode automatic --surface desktop --desktop-bridge app-server` 切换模式，不需要手动编辑配置文件。先查看[模式说明](docs/MODES.md)，再用 `python3 -B scripts/threadbaton_mode.py status --root .` 检查能力。没有 `desktop_bridge: "app-server"` 或宿主能力不足时，命令会明确提示并自动回退手动。它不会控制现有 Codex Desktop 的私有会话。
# ThreadBaton / 接棒

## English

ThreadBaton is a local-first handoff skill for long-running coding tasks. It helps an agent prepare a compact handoff, open an independent Codex Desktop session, pass verified context, require a read-only review, and grant write access only after the review succeeds. If a host capability is missing or a receipt is unclear, it falls back to manual handoff.

The v0.3.0 release focuses on Codex Desktop and Codex CLI. It includes configurable handoff modes (`manual`, `assisted`, `automatic`), configurable compaction and context thresholds, failure recovery, a macOS Skill package, and evidence-backed acceptance tests.

Quick commands:

```text
$threadbaton 自检
$threadbaton 查看模式
$threadbaton 自动接棒
```

See [docs/MODES.md](docs/MODES.md) for configuration and [docs/CHANGELOG.md](docs/CHANGELOG.md) for release details.

## 中文
