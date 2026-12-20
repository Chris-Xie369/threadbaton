# ThreadBaton 当前目标

本阶段目标是完成 Codex 双界面 MVP 的可交付闭环。桌面端和 CLI 保持独立能力边界，任何一个界面的证据都不替另一个界面背书。

| 目标 | 验收条件 | 状态 | 证据 |
| --- | --- | --- | --- |
| 项目级配置 | 可选择 Agent、界面、手动/辅助/自动模式和桌面桥接方式 | 已完成 | `.threadbaton.json`、`docs/MODES.md` |
| Codex CLI MVP | CLI 自动入口、失败回退和手动切回可重复 | 已完成 | `docs/evidence/codex-mvp-trial.json` |
| Codex Desktop app-server MVP | app-server 生命周期、只读拒写、工作区写入、中断和恢复可验证 | 已完成 | `docs/evidence/codex-appserver-lifecycle.json` |
| 桌面端四路径试用 | 配置启用、自动成功、失败回退、用户切回手动全部通过 | 已完成 | `docs/evidence/codex-desktop-mvp-trial.json` |
| 用户可理解 | Skill、README、模式说明和进度表使用同一套边界描述 | 已完成 | `skills/threadbaton/SKILL.md`、`README.md` |
| 公开桌面桥接评估 | 核对 `codex queue`、app-server loaded/queue 接口、Remote Control 最低版本、pairing 和现有 Desktop 附着能力 | 进行中，版本与 pairing 已验证，附着未通过 | `docs/evidence/codex-desktop-public-bridge.json`、`docs/evidence/codex-remote-control-probe.json` |
| 已知线程辅助投递 | 用户明确给出线程 UUID 后可安全排队一条消息，默认不恢复、不取得写入权 | 已完成 | `scripts/codex_desktop_queue.py`、`threadbaton/codex_desktop.py` |
| Desktop 新会话接棒 | 新建 Desktop 会话、传递上下文、只读核对后授予写入权，失败回退手动 | 已完成隔离验收 | `threadbaton/desktop_handoff.py`、`docs/evidence/codex-desktop-session-handoff.json` |
| Desktop 自动接棒入口 | 通过 `$threadbaton 自动接棒` 触发同一项目新会话和安全门控 | 已接入 Skill 入口 | `skills/threadbaton/SKILL.md`、`threadbaton/desktop_handoff.py` |
| Desktop 宿主强制停写 | 通过 `handoff_thread` 中断正在运行的 Desktop turn，并在隔离 worktree 中恢复验收 | 已真实验证 | `docs/evidence/codex-desktop-host-interrupt.json` |
| 质量门槛 | 全量测试通过，证据脱敏，Git 工作区清洁 | 已完成 | `tests/`、Git 状态 |

## 明确边界

桌面端 MVP 使用显式配置的 app-server-backed adapter。它不会读取或控制现有 Codex Desktop 的私有会话状态，也不会把桌面端自动转移到 CLI。没有桥接配置、Codex app-server 不可用或真实请求失败时，自动模式回退手动。

## 完成定义

当质量门槛完成后，本阶段可以标记为 MVP 试用完成。后续工作属于独立阶段，重点是等待或验证公开的 Codex Desktop 宿主桥接，以及在用户明确启用后评估真实业务项目写入入口。当前已发现的 queue 接口仍保持实验状态，不能单独作为自动接棒授权。
