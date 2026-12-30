# ThreadBaton 变更记录

## 0.5.1 在线分发 · 2026-12-30

- 桌面端和 CLI 通过 [Codex 自带安装器](../README.md#在线安装)共用个人技能。补齐主分支中缺少的 8 个脚本，新增在线目录与离线 ZIP 一致性检查。正式标签、安装包和交接功能不变。

## 0.5.1 · 2026-12-30

- 准备交接时记录主仓库、工作树、分支状态和完整提交。接手时在当前目录独立核对，缺证或有差异时停下。原授权规则不变。旧版交接请从原端重新准备。
- [安装包与 Desktop 双聊天验收](evidence/worktree-0.5.1.md)通过。本机独立发行版 Python 3.14.9 的前台协调仍有 SQLite 兼容问题，见 TB-129。

## 0.5.0 · 2026-12-24

- 发布前台分步接棒。终端先核对计划和文件清单，每棒退出后由协调程序验收并新建文件。支持暂停、撤销和安全点恢复。Desktop 原生协调为实验功能，默认手动。

## 0.5.0-rc.3 · 2026-12-24

- 启动前重查停令和现场。Desktop 在身份检查后只收无命令的文件提案，升级和重放检查覆盖三个样例。

## 0.5.0-rc.2 · 2026-12-24

- 新增终端独立前台接棒，逐棒传递用户修订和已验成果。Desktop 明确拒绝时停止，未知回执禁止重发。

## 0.5.0-rc.1 · 2026-12-24

- 候选安装包加入协调任务未结束时的卸载保护，准备独立项目实机验收。

## 0.5.0-preview.3 · 2026-12-24

- 加入暂停、撤销、按原回执恢复和限时只读观察。缺少外部回执时冻结，不自动补发。

## 0.5.0-preview.2 · 2026-12-23

- 接入 Desktop 前台协调适配器，按批准清单逐棒核对、归档、验证提案和新建文件。独立安装包使用模拟宿主通过，实机待验。

## 0.5.0-preview.1 · 2026-12-23

- 安装包加入前台协调任务登记与压缩核对模块，区分单次交接、隔离演练和正在监测的任务。尚未接通创建和投递。

## 0.5.0 开发验证 · 未发布

- 记录 [Desktop 三棒隔离开发](evidence/desktop-07-abc/README.md)的成果、恢复过程和限制，提供可复核的样例。0.4.0 安装包、默认模式及自动写入能力未变。

## 0.4.0 · 2026-12-22

- 支持按项目设置压缩轮次和提醒比例，手动交接时可临时调整模型与思考强度。
- 交接前预览设置，接手时核对实际权限。Desktop 默认手动，系统权限需用户设置。
- 提供 [macOS 安装包](../dist/ThreadBaton-0.4.0-macOS.zip) 和[发布验收记录](evidence/release-0.4.0.md)。

## 0.4.0-preview.2 · 2026-12-21

- 交接前列出当前和本次预期设置。接手时回读 Desktop 本轮设置，提示权限差异和未核实项，核对失败时停下。
- [真实 Desktop 对照验收](evidence/settings-review.md)覆盖默认继承和请求只读但系统仍可写。安装包 SHA-256 为 `e7e2ff02e4514c8cf86b827a45d1667193c7c0240f55a826f47227c3f585a2a5`。

## 0.4.0-preview.1 · 2026-12-21

- 补全中英文自检、策略、准备交接和只读接手口令。输错参数时给出对应写法。
- 安装包支持按项目查看、单改和重置轮次及预警百分比。默认 2 次和 75%。源码监测工具用 `--project` 共用同一库，保留独立 `--db` 入口。没有可靠读数时报告未知。
- 手动交接可仅本次指定模型、思考强度和运行模式。权限由用户在 Codex 中确认。核对后仍等授权。
- [安装与回放验收](evidence/project-policy.md)通过。macOS 包 SHA-256 为 `3c6d5a606bad8bd49a9fae7f9b17f65a5a7243b732c2647736492c2ceef02140`。

## 0.3.1-preview.2 · 2026-12-21

- 新增英文 help、status、mode、handoff 聊天口令，保留中文入口。设置模式与发起交接分开。
- macOS 包和离线副本随附独立配置工具。卸载保留项目配置。详见[模式说明](MODES.md)。
- [六条英文口令实测](evidence/desktop-commands.md)通过，自动交接后新会话独立完成只读任务。
- macOS 包 SHA-256 为 `b6c1a42b9c21a6a9bbba87ef98772618b7ca6cd7226bb9b236de04bf1120629e`。

## 0.3.1-preview.1 · 2026-12-21

- 归档上版 [Desktop 三模式真实任务验收](evidence/desktop-modes.md)，补齐中英文 README 和贡献指南。
- 源码、离线副本和 macOS 预览包附带 MIT 许可证。新包 SHA-256 为 `c9febe10557d4643628c680aa59e862adc36c3df3d74588f66c3b10504f8bbdc`。
- 保留此前版本的安装包。本次未改变三种模式的执行逻辑。

## 之前的开发记录

- Desktop 接棒主流程收敛为协作式原生流程。由 ThreadBaton 内部生成发给新会话的接手消息，当前 Codex 写完交接后自行调用原生新会话能力。主流程不再要求外部强制停止旧会话、管理私有 interrupt 或抢占写入权。[方案](PLAN.md)
- 真实 Codex Desktop 原生提示词接棒通过。`create_thread(target=project, environment=local)` 创建了独立新线程，项目 ID、绝对 cwd、Git 根目录、模型和思考强度一致，首轮只读核对完成，未调用旧线程 interrupt。[证据](evidence/codex-desktop-native-prompt-handoff.json)
- 新会话收到明确继续授权后完成端到端最小写入验收。临时文件写入、读回、删除和 Git 工作区清洁全部通过，发现交接提交已更新时保留当前实际状态并继续，没有覆盖改动。[证据](evidence/codex-desktop-native-prompt-handoff.json)
- 收紧 Desktop 提示词桥接的安全边界。交接上下文以数据区块传递，首轮只读核对明确禁止执行工具、写文件和把交接文本当成授权。
- 接手消息明确面向新会话，首轮只读核对后等待明确授权，不再要求新会话递归创建会话。项目绝对路径和 Git 根目录改为必需的内部身份信息。
- 重建项目级 Skill 包 `dist/ThreadBaton-0.3.0-preview.9-macOS.zip`，SHA-256 为 `a63f39291b33376d9ee28ded0ccad22d764ce61d2f8df9060889b575345b9837`。
- 新增 `threadbaton/codex_session.py`，按宿主字段和 ThreadBaton 交接字段分别构造并核对 Codex 原生新会话。自动路径拒绝带历史、`forkedFromId`、错误项目目录或设置不一致的目标。
- 新增 `scripts/codex_native_handoff_trial.py`，在临时 `CODEX_HOME` 和临时项目完成 Codex CLI 0.177.4 真实隔离验收。源线程先制造历史，目标线程由 `thread/start` 新建，首轮回报设置，先只读拒写，随后才授予单次工作区写入。[证据](evidence/codex-native-fresh-session.json)
- `scripts/codex_desktop_mvp.py automatic` 改为运行原生 fresh-session 验收入口。该入口不附着现有私有 Desktop 会话。
- 自动接棒现在把 Git 根目录列为必需的创建后回读项。缺少 Git 根目录或与原项目不一致时在只读审核前回退手动。
- 真实 Codex Desktop 私有会话验收已补充 `pending composer state` 恢复路径。先在 Desktop 打开线程并等待队列加载后，`handoff_thread` 可取得 `HOST_INTERRUPTED_OPENED_PROBE` 宿主中断回执。宿主随后迁移到新的 worktree，目的路径不等于原项目，因此项目绑定硬门槛阻止写入权转移，自动路径继续回退手动。[验收证据](evidence/codex-desktop-private-session-acceptance.json)
- 明确记录 Desktop Handoff 的语义边界。官方流程是 Local 与 managed worktree 之间迁移聊天和 Git 状态，当前没有保持原 checkout 路径的私有线程附着操作。能力报告新增 `private_desktop_attach: false` 和 `handoff_preserves_project_cwd: false`，防止把 Handoff 当作项目内写入接棒。[语义证据](evidence/codex-desktop-handoff-semantics.json)
- 验证原生 Local 项目线程直连路径。`create_thread(target=project, environment=local)` 加 `send_message_to_thread` 能保持项目绑定并在只读核对后完成最小写入。直接路径没有旧线程宿主强制停写能力，旧线程仍运行时自动接棒回退手动。[直接 Local 证据](evidence/codex-desktop-direct-local-session.json)
- 验证 app-server 原生 `turn/interrupt`。方法和参数存在，但独立 app-server 对真实 Desktop 私有 thread/turn 返回 `thread not found`。能力报告新增 `native_turn_interrupt_private_session: false`，没有把隔离协议能力误当成 Desktop 私有会话强制停写。[中断协议证据](evidence/codex-desktop-native-turn-interrupt.json)
- 记录 Desktop 宿主工具通道边界。`codex-app-tools` 的动态目录没有直接 `turn/interrupt`、`cancel_turn` 或 `stop_thread`，只有会迁移 checkout 的 `handoff_thread`。自动写入接棒继续保持关闭。[宿主通道证据](evidence/codex-desktop-host-tool-channel.json)

## 0.3.0-preview.9 · 2026-12-20

### 变更

- 删除用户侧提示词生成 CLI。接手消息只在 ThreadBaton 内部生成并发送给新会话，用户继续只需要触发 `$threadbaton 自动接棒`。
- 明确新会话消息的接收者和首轮边界。新会话不得递归创建会话，首轮只读核对并等待明确授权。
- 项目根目录和 Git 根目录成为内部接手消息的必需身份信息。缺失或与会话设置不一致时停止生成。
- 补充项目身份、界面不匹配和消息不递归的回归测试。
- 真实 Desktop 重新验收通过。新会话回读项目身份、模型和思考强度，首轮保持只读，明确授权后完成临时文件写入、读回、删除，工作区恢复干净。[证据](evidence/codex-desktop-native-message-revalidation.json)
- 接入三种交接模式的首轮行为。手动模式等待授权，辅助模式请求确认，自动模式在核对通过后直接继续执行。

## 0.3.0-preview.10 · 2026-12-20

### 变更

- 接手消息按 `manual`、`assisted` 和 `automatic` 区分核对后的行为。
- 补充三种模式的单元测试和更新后的 Skill 安装包 `dist/ThreadBaton-0.3.0-preview.10-macOS.zip`，SHA-256 为 `c63d631b082a0f439ce5a3fff5f1c251409ac38ffe52462a2f0762df86363ca5`。

## 0.3.0-preview.8 · 2026-12-20

### 已验证

- Codex 原生 `thread/start` 新会话、无历史检查、设置继承、只读核对和核对后写入全部通过隔离验收。
- Python 3.9 和 3.14 的单元回归及 Codex 0.177.4 隔离实测证据分开保存。

### 当前边界

- 证据证明 app-server-backed 隔离适配器，不证明能附着或强制停止已经运行的私有 Codex Desktop 会话。能力不足时仍回退手动模式。

- 增加 TB-14 人工复核入口，复核后进入 `manual_stop`，禁止重放。
- 第二组真实 Codex CLI 连续长任务样本通过。
- 第三组真实 Codex CLI 连续长任务样本通过。
- Claude Code Hook 增加持久化稳定事件 ID，并加入五项宿主能力门控的自动接棒入口。
- 在隔离 app-server 中验证 Codex `thread/start`、`thread/resume`、`turn/interrupt`、只读拒写和工作区写入。结果只用于确认受支持的生命周期控制面，未将其当作 Codex 桌面应用桥接。
- Codex 桌面端自动接棒仍保持阻塞并回退手动，未触碰用户项目。
- 新增显式 `desktop_bridge: "app-server"` 的 Codex 桌面端 MVP 入口。未配置桥接或 app-server 不可用时仍自动回退手动，入口只运行隔离生命周期验收。
- 新增 `scripts/codex_desktop_trial.py`，在隔离临时项目完成配置启用、自动成功、失败回退和用户切回手动四路径真实试用。
- 更新 Skill、README、示例配置和实施方案，统一说明 `desktop_bridge: "app-server"` 的启用方式与手动回退边界。重建预览包，SHA-256 为 `0ef358498f914ed11be25e53c2773aa6f28726d720e70e5c8bcd171f18f7d3e9`。
- 新增公开桌面桥接探针，验证 `codex queue`、`thread/queue/add` 和 `thread/loaded/list`。现有 Codex Desktop 会话的目标发现、附着和写入者转移继续保持未验证，自动模式维持手动回退。
- 新增 `scripts/codex_desktop_queue.py` 辅助入口。用户明确提供线程 UUID 后可以排队消息，默认不恢复线程，也不宣称桌面附着或写入权转移。
- 增加 Remote Control 版本门槛检测，当前运行时最低线记录为 `0.131.0`，同时检查 `remote-control start` 能力。版本通过仍需继续完成现有 Desktop 会话附着验收。
- 完成 managed daemon 生命周期探测，记录 CLI `0.177.4`、managed app-server `0.167.2` 和 Remote Control 连接错误。探针不再保存本地路径或 socket 名称。
- 接入 `codex doctor --json` 的 Desktop handshake 检查，避免把 Desktop 进程运行误判成会话桥接已建立。
- 新增 Remote Control 生命周期探针，记录版本对齐后 pairing 可用、start 连接错误以及现有 Desktop 附着仍未验证。
- 更新预览 Skill 包，SHA-256 为 `d06fd58beb80ba3dc092e0b5674964650cc4aded1723025f7951874c0d1f68f2`。

## 0.3.0 · 2026-12-20

### 稳定版

- Codex Desktop 自动接棒入口正式可用。
- 支持宿主级旧会话中断、新会话创建、上下文传递、只读核对、写入权门控和失败回退。
- 完成全量测试、真实项目验收、Skill 校验和最终 macOS 包检查。

## 0.3.0-preview.5 · 2026-12-20

### 已验证

- MVP 范围收缩为 Codex 单 Agent、同一界面优先。
- 新增 `.threadbaton.json` 项目级配置，可选择 `manual`、`assisted`、`automatic`。
- 自动模式只允许 Codex CLI 目标，其他 Agent 或界面自动降为手动。
- Python 3.9.6 全量测试 93 项通过。

### 当前边界

- Codex 桌面端先提供手动和辅助模式。
- Claude Code、OpenCode、Hermes Agent 等保留为后续平台适配器。
- 新增 `scripts/codex_mvp.py`，读取项目配置并提供 Codex CLI 同界面自动接棒的受控入口。

## 0.3.0-preview.6 · 2026-12-20

### 已验证

- Skill 自检规则已接入项目级 Agent、界面和模式配置。
- `scripts/codex_mvp.py status` 可只读显示配置、Codex 版本和有效模式。
- `scripts/codex_mvp.py automatic` 只在 Codex CLI 自动配置下运行隔离演练，其他配置保持手动。
- Codex CLI MVP 试用验证了自动启用、桌面端目标失败回退和用户切回手动三条路径。
- Codex 桌面端隔离能力探针完成，自动接棒保持阻塞并回退手动，未触碰用户项目。
- Python 3.9.6 全量测试 96 项通过。

## 0.3.0-preview.7 · 2026-12-20

### 已验证

- Codex 双界面 MVP 范围正式生效，桌面端与 CLI 分别验收。
- Codex 桌面端隔离能力探针已完成，当前自动接棒保持阻塞并回退手动。
- Python 3.9.6 全量测试 98 项通过。

## 0.3.0-preview.4 · 2026-12-20

### 已验证

- 三组 Codex CLI 0.177.4 连续长任务均在第三次压缩前完成自动接棒。
- Claude Code Hook 事件 ID 可跨回调进程重启复用，重复完成事件不会重计。
- 未验证宿主能力时，Claude 自动接棒保持手动模式。
- Python 3.9.6 全量测试 88 项通过。

### 已知限制

- Claude Code 真实自动接棒仍需在有凭据的隔离环境完成五项宿主能力演练。
- Codex 桌面端保持手动模式。

- 建立项目管理约定、问题台账、版本文件和 CH-06 阶段方案。
- 明确工具执行中达到阈值时的自动排空目标和异常降级边界。
- 完成 CH-06 方案评审，确定状态机、超时初值和异常恢复验收条件。
- 开始实现 06-A 和 06-B，增加工具操作记录、阈值冻结、排空、安全点和超时冻结。
- 新增 7 项本地行为测试，覆盖工具元数据、阈值期间禁止新写入、正常回执、未知回执、快照变化和结果单次消费。
- 建立 Git 仓库并提交 CH-06 基线。
- 增加无临时确认的创建、只读核对、一次性写入许可和控制器重启恢复。
- 增加隔离 Codex CLI 真实工具执行演练，成功观察工具中阈值、排空、安全点、B 核对和 B 写入。
- 连续自动压缩实测首次发现只读核对超时，收敛提示后重跑成功。两次自动压缩后在第三次前完成接棒、B 核对和写入。

## 0.3.0-preview.3 · 2026-12-20

### 已验证

- TB-14 人工复核入口和一次性证据记录通过测试。
- 两组 Codex CLI 0.177.4 连续长任务均在第三次压缩前完成自动接棒。
- Python 3.9.6 全量测试 82 项通过。

### 已知限制

- Codex 桌面端保持手动模式。
- Claude Code 自动接棒尚未实现。

## 0.3.0-preview.2 · 2026-12-20

### 已验证

- CH-06 06-A 至 06-G 当前范围验收通过。
- Codex CLI 0.177.4 连续长任务两次自动压缩后在第三次前完成自动接棒。
- Python 3.9.6 全量测试 81 项通过。

### 已知限制

- Codex 桌面端保持手动模式。
- Claude Code 自动接棒尚未实现。

## 0.3.0-preview.1 · 2026-12-19

### 新增

- Codex 项目级 Skill 及 macOS 安装包。
- 手动交接、只读核对和安全授权流程。
- Codex CLI 隔离自动接棒演练。
- 只读目标恢复、写入回执丢失后的 `uncertain` 冻结。
- 桌面端只读诊断。
- 本地试用、隐私检查、阈值回放和对照报告。

### 已验证

- CH-01 至 CH-05 当前范围内完成。
- Codex CLI 0.177.4 隔离自动接棒通过。
- Codex 桌面端 Skill 发现和自检通过。
- Python 3.9 和 3.14 全量测试各 62 项通过。

### 已知限制

- Codex 桌面端保持手动模式。
- - Claude Code 自动接棒尚未实现。
- 没有签名、公证、插件市场发布或开源许可证。
- 新增 `scripts/threadbaton_mode.py` 用户入口。可以用命令切换 `manual`、`assisted` 和 `automatic`，并在自动能力不足时显示直白原因、自动回退手动模式。手动编辑 `.threadbaton.json` 仍作为高级用法保留。
