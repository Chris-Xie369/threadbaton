# ThreadBaton 维护范围

**0.5.1 已进入维护期，默认手动交接。** 我们优先处理日常接手时遗漏最新要求、覆盖已有改动、重复执行操作和认错项目等问题。[反馈时请去除私人信息](../CONTRIBUTING.md)。

0.5.1 仅补齐[分支与工作树核对](MODES.md#分支与工作树)。其他功能冻结。

| 需求 | 建议 |
| --- | --- |
| 安装 | [桌面端和终端在线安装](../README.md#在线安装)。共用 Codex 主目录时只装一次。单个项目可选 macOS ZIP |
| 换个聊天继续工作 | 先用[三步交接](../README.md#第一次使用)。同一项目和界面内，旧端停写，新端先核对，等你授权再继续 |
| 不安装 Skill | 复制[中英文手动提示](../templates/RESUME.md)。这是文字流程，其他助手的原生接棒未经验收 |
| 终端按步骤交付新文件 | 在独立项目中[预览并批准清单](MODES.md#前台分步接棒)，保持终端打开 |
| 自动接管长任务 | Desktop 多聊天协调仍属实验。无人值守、自动跨界面或跨助手接管均未开放 |

[0.5.1 正式包验收](evidence/worktree-0.5.1.md)列出已验证的情况。选择自动模式不会启动后台服务。旧端可能仍有写权限，结果不明时先核实，禁止重复发起。

## 历史验证

下表保留早期试验记录。单项试验成功不代表整条自动接棒流程可用。

| 目标 | 验收条件 | 状态 | 证据 |
| --- | --- | --- | --- |
| 项目级配置 | 可选择 Agent、界面、手动/辅助/自动模式和桌面桥接方式 | 已完成 | `.threadbaton.json`、`docs/MODES.md` |
| Codex CLI MVP | CLI 自动入口、失败回退和手动切回可重复 | 已完成 | `docs/evidence/codex-mvp-trial.json` |
| Codex Desktop app-server MVP | app-server 生命周期、只读拒写、工作区写入、中断和恢复可验证 | 已完成 | `docs/evidence/codex-appserver-lifecycle.json` |
| 桌面端四路径试用 | 配置启用、自动成功、失败回退、用户切回手动全部通过 | 已完成 | `docs/evidence/codex-desktop-mvp-trial.json` |
| 用户可理解 | Skill、README、模式说明和进度表使用同一套边界描述 | 已完成 | `skills/threadbaton/SKILL.md`、`README.md` |
| 公开桌面桥接评估 | 核对 `codex queue`、app-server loaded/queue 接口、Remote Control 最低版本、pairing 和现有 Desktop 附着能力 | 已暂缓，版本与 pairing 已验证，附着未通过 | `docs/evidence/codex-desktop-public-bridge.json`、`docs/evidence/codex-remote-control-probe.json` |
| 已知线程辅助投递 | 用户明确给出线程 UUID 后可安全排队一条消息，默认不恢复、不取得写入权 | 已完成 | `scripts/codex_desktop_queue.py`、`threadbaton/codex_desktop.py` |
| Desktop 原生新会话接棒 | 当前 Codex 写交接后调用原生新会话，新会话在同一项目先完成首轮只读核对 | 真实接手消息接棒已通过 | `threadbaton/desktop_handoff.py`、`skills/threadbaton/SKILL.md`、`docs/evidence/codex-desktop-native-message-revalidation.json` |
| Desktop 三种接手模式 | 手动等待授权、辅助请求确认、自动核对通过后直接执行 | 真实项目 3/3 通过 | [实测范围](evidence/desktop-modes.md) |
| Desktop 自动接棒入口 | 通过 `$threadbaton 自动接棒` 让当前 Codex 写交接并调用原生新会话 | 已接入 Skill 入口和内部接手消息生成器 | `skills/threadbaton/SKILL.md`、`threadbaton/desktop_handoff.py`、`tests/test_desktop_handoff.py` |
| Desktop 宿主强制停写 | 通过外部接口控制旧 Desktop 私有线程 | 已移出 Desktop 主流程，保留历史诊断证据，不再继续研究 | `docs/evidence/codex-desktop-native-turn-interrupt.json`、`docs/evidence/codex-desktop-host-tool-channel.json` |
| 质量门槛 | 全量测试通过，证据脱敏，Git 工作区清洁 | 已完成 | `tests/`、Git 状态 |

## 明确边界

桌面端 MVP 优先调用 Codex 原生的新会话能力，不把 app-server 或 bridge 暴露给用户配置。当前 Codex 传递原会话的模型、思考强度、持续模式、目标模式和任务上下文。新会话是无历史独立线程，并先核对项目身份和会话设置。手动模式等待授权，辅助模式请求确认，自动模式核对通过后直接继续。宿主能力不足或真实请求失败时，自动模式回退手动。当前证据证明隔离 app-server 适配器，不证明能附着已经运行的私有 Desktop 会话。
