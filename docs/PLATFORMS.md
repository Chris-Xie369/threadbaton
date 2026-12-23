# ThreadBaton（接棒） · 平台接入与官方资料

[首页](../README.md) · [实施方案](PLAN.md) · [验收清单](ACCEPTANCE.md)

以下整理的是官方文档提供的接入线索。**两平台已完成隔离压缩观测。Codex 的独立演练程序已验证自动移交和只读确认后的中断恢复。** 见[实机报告](evidence/CH-03.md)和[复现步骤](LIVE.md)。 实施时分别记录工具、版本、运行方式、操作系统和验证日期。桌面端、命令行和自建客户端各占一行。

## 先判断能自动到哪一步

| 实测能力 | 可以提供给用户的功能 |
| --- | --- |
| 只能读写文档 | 手动保存交接记录，复制提示到新会话 |
| 能稳定识别压缩完成 | 记录次数，第二次完成时提醒准备交接 |
| 另有可信的当前窗口读数 | 接近预警线时提醒切换 |
| 另能控制新旧会话的写入、创建干净会话、启动首轮、确认接手、处理失败 | 用户启用后允许自动接力 |

每项能力记录为「未测」「通过」「不支持」或「条件受限」，附复现步骤。某项关键条件不满足时，退回到实际能做到的一级。任何模式都需保留手动入口。

## CH-07 接口核查

2026-12-24 · 本版两个前台入口分别验收。安装版通过 `codex exec --ephemeral --ignore-user-config --sandbox read-only --json` 启动每一步，禁用命令工具、插件与 Hook 等，使用结构化输出。真实 [CLI 0.177.4 三组](evidence/cli-07/README.md)的每一步均有会话开始、轮次开始、最终答复、轮次完成和进程退出。适配器拒绝额外工具事件，不宣称其他版本也支持相同参数。[Desktop 26.1218.42203](evidence/rc-0.5.0-desktop.md)在本次宿主审批处拒绝新建。原生连续接棒列为实验功能。两个入口之间不自动切换。

2026-12-22 · [0.4.0 本地核查](evidence/auto-baseline-0.4.0.md)与公开接口对照。以下是候选方案的依据。客户端版本、是否启用、项目是否受信及实际事件覆盖需在目标机逐一确认。

| 接口 | 可验证的用途 | 不能据此推断 |
| --- | --- | --- |
| [Codex Hooks](https://learn.chatgpt.com/docs/hooks) 的 PreCompact、PostCompact | 识别压缩前后及触发方式。PostToolUse 可给模型补充上下文 | turn_id 无法唯一标识同轮多次压缩。PostCompact 普通文本输出被忽略。不能假设助手已收到接棒请求 |
| [工具 Hook 的覆盖范围](https://learn.chatgpt.com/docs/hooks#tool-coverage) | 观察支持的工具路径，试验阻止后续写操作 | 已运行命令的后续输入等路径可能不再经过 PreToolUse。不能用 Hook 单独保证旧端失去写入能力 |
| [Codex App Server](https://learn.chatgpt.com/docs/app-server) | 在受控服务中关联 contextCompaction 的开始与完成、用量通知、thread/start 和 turn/completed。按版本核实历史分页，必要时查 thread/turns/list | 中断请求受理不能证明工具已退出。缺失历史字段不能按空历史处理。独立服务的能力不能套用到 Desktop 已有聊天 |
| [Worktrees 与 Handoff](https://developers.openai.com/codex/app/worktrees/) | 在 Local 与 Worktree 之间迁移现有聊天及 Git 状态 | 无法满足原目录新建独立空会话这一要求 |

工具声明中，create_thread 要求用户明确请求，send_message_to_thread 要求用户明确许可，另一会话的请求不能代替用户。create_thread 支持指定项目和 Local，未见直接设置沙箱、审批策略或原地强停指定 turn 的工具。wait_threads 也可因需要关注而返回。若宿主不支持任务级预授权，保留单次显式请求，不用 Hook 或排队消息代替用户。

2026-12-23 [固定协调者](evidence/desktop-07-coordinator.md)与[三棒开发](evidence/desktop-07-abc/README.md)在隔离项目实测创建、投递、归档及历史查询。该版 Desktop 的命令输出在 `output.text`，还需检查 `output.truncated`、命令终态和实际值。三次创建回执返回后，列表均需再查询一次才确认归属。协调者也可能遇到压缩和长采样空档，不能据此承诺持续后台监测或强制停写。

## Codex · 首选验证平台

| 要验证的事 | 官方资料及实现注意点 |
| --- | --- |
| 压缩开始与完成 | [Codex Hooks](https://developers.openai.com/codex/hooks/) 说明了 `PreCompact`、`PostCompact` 和 `trigger` 的 `manual`、`auto` 两种值。只在确认完成后计数。`turn_id` 标识一轮对话，单凭它无法区分同轮多次压缩。 |
| 更细的事件 | [App Server 事件](https://developers.openai.com/codex/app-server/) 中可观察 `contextCompaction` 项及其 ID。优先取 `item/completed`，不依赖已弃用的 `thread/compacted`。若同时接入 Hook，选一个权威来源计数，另一个只作核对。 |
| 用量预警 | [App Server](https://developers.openai.com/codex/app-server/) 提供 `thread/tokenUsage/updated`。用隔离样例核对压缩前后实际变化、读数延迟和可用窗口。累计消耗不可直接换算成当前占用。无法验证口径时只报次数。 |
| 全新会话 | [App Server 会话操作](https://developers.openai.com/codex/app-server/) 提供 `thread/start`、`turn/start`，可依次创建会话并发出接手任务。`thread/resume` 是恢复，`thread/fork` 会带入历史，两者都不满足干净启动的要求。 |

### 已验证的 app-server 控制面

在临时 `CODEX_HOME` 和临时工作区中，`scripts/codex_appserver_lifecycle_probe.py` 已真实验证以下接口。

- `thread/start` 可以明确返回 `readOnly` 或 `workspaceWrite` 沙箱。
- 只读线程尝试写文件时文件没有产生，工作区写线程可以写入临时标记文件。
- 活动 turn 的 `turn/interrupt` 请求收到成功响应。旧探针未等待同一 turn 的中断终态，CH-07 需补验。
- 进程重启后 `thread/resume` 可以找回线程和历史。当前实测恢复结果返回 `readOnly` 沙箱，因此不会通过恢复动作静默获得写权限。

这证明的是 Codex app-server 这个受支持的生命周期主机。ThreadBaton 现在提供一个显式启用的 app-server-backed desktop MVP，它把桌面配置绑定到这个生命周期主机。它仍然没有附着、停止或取得现有 Codex 桌面应用私有状态的能力。没有显式桥接配置或 app-server 不可用时，桌面端自动模式回退手动。证据见[桌面端探针](evidence/codex-desktop-isolated.json)和[app-server 生命周期验收](evidence/codex-appserver-lifecycle.json)。

### 公开桌面桥接评估

本机 Codex CLI 0.177.4 暴露了 `codex queue --thread <id> --message <text>`，并在 app-server 协议中支持 `thread/queue/add`、`thread/queue/list` 和 `thread/loaded/list`。这些接口已在隔离 app-server 中验证。官方源码把 `thread/queue/add` 标记为 experimental，队列请求需要 `clientUserMessageId`，但没有提供可查询的接纳结果或幂等去重保证。[Codex queue 实现](https://github.com/openai/codex/blob/main/codex-rs/tui/src/session_queue_commands.rs) · [协议定义](https://github.com/openai/codex/blob/main/codex-rs/app-server-protocol/src/protocol/common.rs)

这组接口仍不能证明外部客户端已经附着到现有 Codex Desktop 所拥有的线程。当前机器的公开 remote-control 命令报告远端控制已在线，但客户端连接失败。受管理的本地 daemon socket 也没有可连接的公开端点。现有桌面线程的目标发现、附着控制和写入者转移均保持未验证，因此自动模式继续回退手动。[公开桥接探针](evidence/codex-desktop-public-bridge.json)

当前适配器把 `0.131.0` 作为 Remote Control daemon-managed 运行时的最低版本线，并同时检查 `remote-control start --help` 和 managed app-server 的实际版本。当前 CLI `0.177.4`、managed app-server `0.167.2` 都通过版本门槛，但 Remote Control 连接仍失败。这是能力检测门槛，不是现有 Desktop 会话附着的成功证明。低于该版本、版本无法解析或命令缺失时，桥接能力直接判定不可用。

另外读取 `codex doctor --json` 的公开诊断摘要。只有出现有效的 Desktop app-server handshake 才能进入后续附着验收。当前摘要为没有记录 handshake，因此保持手动回退。

Remote Control 的短期 pairing 码也已实测可生成。当前 `pair --json` 返回 environment ID 和过期时间，但 `start --json` 同时报告连接错误，且配对结果没有提供现有 Desktop 线程清单、附着确认或写入者转移回执。配对能力单独记为可用，桌面自动接管仍记为阻塞。[Remote Control 探针](evidence/codex-remote-control-probe.json)

[压缩前 Hook](https://developers.openai.com/codex/hooks/) 的 `continue: false` 可以让 Codex 在压缩前停止。先在隔离环境验证停止后的恢复办法、仍在运行的工具和未完成工作。不能把停止返回值当成写入权已经转交的证明。

首个验证用例应单独检查用户能否在目标客户端找到并继续新会话。自建客户端成功拿到线程 ID，只能证明这条接口调用成功。不要依赖某个助手私有的创建工具、桌面点击脚本或个人会话日志目录。

## Claude Code · 第二个验证平台

- [Hooks 参考](https://code.claude.com/docs/en/hooks) 说明了 `PreCompact` 和 `PostCompact`。后者可通知外部程序更新计数，无法在压缩后阻止本次操作。过滤掉载荷中的 `compact_summary`，避免把私人摘要写入状态库。
- [状态栏输入](https://code.claude.com/docs/en/statusline) 中的 `context_window.used_percentage` 是候选读数。要测试首次调用前的空值和刷新滞后。忽略账户额度百分比。
- [压缩前控制](https://code.claude.com/docs/en/hooks) 要区分正常压缩和超限后的恢复。阻止恢复压缩可能导致请求失败。默认先做观察与提醒。
- CLI 已提供会话 ID、恢复、后台、停止和工具选择参数。ThreadBaton 已实现稳定 Hook ID、只读工具集和能力门控接棒入口。创建新会话、暂停旧端工具和验证接手仍需在有凭据的隔离环境逐项实测，首轮不默认承诺全自动。

## 移植到其他编程助手

按顺序记录以下六项。只要能读 Markdown，就能试用[通用规则](../templates/RULES.md)和[交接模板](../templates/HANDOFF.template.md)。

1. 如何识别工作区、任务、根会话、子会话、恢复和历史分支？
2. 如何知道压缩已完成？重复事件能否可靠去重？发现丢失时能否补查？
3. 如何读到当前窗口占用？压缩后能否辨别新旧读数？
4. 能否暂停旧端新写入，并确认已开始的任务是否仍在修改文件？
5. 能否创建无旧历史的会话，先限制为只读，再允许写入？创建结果能否查询？
6. 如何接收用户的取消、暂停、修正和目标端的接手确认？能否阻止旧端恢复写入？

### 建议记录格式

| 平台与版本 | 客户端及系统 | 日期 | 能力项 | 复现动作 | 观察结果及脱敏证据 | 限制与可用模式 |
| --- | --- | --- | --- | --- | --- | --- |
| Codex CLI 0.177.4 | 命令行，macOS 27.2.1 arm64 | 2026-12-19 | 独立会话手动接棒 | 新建只读会话，按 ID 继续，分轮暂停与授权 | [通过 6 项](evidence/CH-01-CODEX.md) | 手动。未测压缩、用量、桌面端可见性 |
| Codex CLI 0.177.4 | 自建 App Server stdio，macOS 27.2.1 arm64 | 2026-12-19 | 手动与自动压缩、恢复、读数 | 临时 Hook 与事件流交叉核对 | [通过两轮](evidence/CH-03.md) | 计数与准备提醒可用。读数仅作诊断 |
| Codex CLI 0.177.4 | 隔离 App Server 与 TUI，macOS 27.2.1 arm64 | 2026-12-19 | 窗口校准与自动接棒 | 单独对照 `/status`，两次手动压缩后触发真实接棒 | [一次通过](evidence/CH-04.md) | 只限受控进程和新鲜读数，详见后续补验 |
| Codex CLI 0.177.4 | 隔离 App Server，macOS 27.2.1 arm64 | 2026-12-19 | 连续自动压缩与目标找回 | 工具输出增长、单独中断只读目标 | [实机对照](evidence/CH-05.md) · [服务恢复](evidence/CH-04-RECOVERY.md) | 小窗口受控演练。已验证落盘后丢失整轮回执不重发 |
| Codex 桌面端 | 桌面客户端 | 2026-12-19 | 历史和本地压缩窗口 | 只读核对 | [两来源不一致](DESKTOP.md) | 仅手动，当前占用未知 |
| Claude Code 2.1.347 | 交互 CLI，macOS 27.2.1 arm64 | 2026-12-20 | Hook 去重与接棒能力评估 | 临时 Hook、持久化事件 ID、CLI 能力核对 | [CH-06 评估](evidence/CH-06.md) · [Claude 证据](evidence/claude-auto-evaluation.json) | 本地事件 ID 可跨回调重启。自动接棒入口已做能力门控，真实宿主演练因临时配置无凭据受阻 |

开发初期优先保存精简的模拟事件。实机事件只提取必要字段，每次升级后复核关键能力。
