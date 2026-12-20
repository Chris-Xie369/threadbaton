# ThreadBaton 变更记录

## Unreleased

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
