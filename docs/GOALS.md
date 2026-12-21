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
| Desktop 原生新会话接棒 | 当前 Codex 写交接后调用原生新会话，新会话在同一项目先完成首轮只读核对 | 真实接手消息接棒已通过 | `threadbaton/desktop_handoff.py`、`skills/threadbaton/SKILL.md`、`docs/evidence/codex-desktop-native-message-revalidation.json` |
| Desktop 三种接手模式 | 手动等待授权、辅助请求确认、自动核对通过后直接执行 | 真实项目 3/3 通过 | [实测范围](evidence/desktop-modes.md) |
| Desktop 自动接棒入口 | 通过 `$threadbaton 自动接棒` 让当前 Codex 写交接并调用原生新会话 | 已接入 Skill 入口和内部接手消息生成器 | `skills/threadbaton/SKILL.md`、`threadbaton/desktop_handoff.py`、`tests/test_desktop_handoff.py` |
| Desktop 宿主强制停写 | 通过外部接口控制旧 Desktop 私有线程 | 已移出 Desktop 主流程，保留历史诊断证据，不再继续研究 | `docs/evidence/codex-desktop-native-turn-interrupt.json`、`docs/evidence/codex-desktop-host-tool-channel.json` |
| 质量门槛 | 全量测试通过，证据脱敏，Git 工作区清洁 | 已完成 | `tests/`、Git 状态 |

## 明确边界

桌面端 MVP 优先调用 Codex 原生的新会话能力，不把 app-server 或 bridge 暴露给用户配置。当前 Codex 传递原会话的模型、思考强度、持续模式、目标模式和任务上下文。新会话是无历史独立线程，并先核对项目身份和会话设置。手动模式等待授权，辅助模式请求确认，自动模式核对通过后直接继续。宿主能力不足或真实请求失败时，自动模式回退手动。当前证据证明隔离 app-server 适配器，不证明能附着已经运行的私有 Desktop 会话。

## 完成定义

本阶段协作式接棒 MVP 试用已完成。后续工作属于独立阶段，重点是等待或验证公开的 Codex Desktop 宿主桥接，以及在用户明确启用后评估真实业务项目写入入口。当前已发现的 queue 接口仍保持实验状态，不能单独作为自动接棒授权。
