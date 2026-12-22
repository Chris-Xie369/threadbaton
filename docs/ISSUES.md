# ThreadBaton 问题台账

状态使用 `开放`、`处理中`、`已验证`、`已降级`、`已关闭`。优先级使用 `P0` 至 `P3`。

| 编号 | 优先级 | 状态 | 问题 | 影响 | 处理和证据 |
| --- | --- | --- | --- | --- | --- |
| TB-30 | P2 | 已验证 | 口令和报错缺示例 | 不易纠错 | [中英文安装测试](evidence/project-policy.md) |
| TB-31 | P1 | 已验证 | 安装包缺项目策略 | 配置与提醒可能不一致 | [共用策略库及事件回放](evidence/project-policy.md) |
| TB-34 | P1 | 已验证 | 交接缺前后对照 | 可能把期望当成实际权限 | [四项对照与真实差异提示](evidence/settings-review.md) |
| TB-33 | P1 | 已降级 | Desktop 代开不能指定系统权限 | 请求只读后仍可能具备工作区写入权限 | [实测 B](evidence/project-policy.md)，请用户在 Codex 自行设置并核实 |
| TB-32 | P1 | 已验证 | 手动交接不能临时调整设置 | 可能误改长期偏好或权限 | [单次请求与等待授权测试](evidence/project-policy.md) |
| TB-29 | P1 | 已验证 | 安装包缺少模式脚本 | 普通项目无法保存模式 | 随包提供独立命令工具，见 `tests/test_package.py` |
| TB-05 | P1 | 已降级 | Codex 真实窗口公式只校准到 CLI 0.177.4 | 其他版本不能启用百分比自动触发 | `docs/evidence/CH-04.md`，未知时手动 |
| TB-06 | P1 | 处理中 | Claude Hook 本身没有 occurrence ID，已由控制器持久化生成稳定本地 ID | 自动接棒仍需真实宿主五项能力证明 | `threadbaton/claude.py`、`threadbaton/claude_relay.py`、`docs/evidence/CH-06.md` |
| TB-07 | P1 | 部分验证 | 宿主和控制器同时中断后的更大范围恢复未覆盖 | 回执缺失时仍需人工核查 | `docs/evidence/CH-04-RECOVERY.md` |
| TB-11 | P1 | 已降级 | 大量用户消息可能直接越过阈值并发生第三次压缩 | 可能错过自动接棒窗口 | `docs/evidence/ch04-growth-overrun.jsonl`，停止追加并保留手动入口 |
| TB-12 | P1 | 已验证 | Codex 桌面端历史接口和本地记录曾出现计数与时效差异 | 桌面端百分比和自动切换不能信任 | `docs/DESKTOP.md`，当前只读诊断 |
| TB-13 | P0 | 已验证 | 工具执行中达到阈值时的自动排空状态机已实现 | 真实长任务可在第三次压缩前自动接棒 | 06-A 至 06-G 验收记录与真实连续长任务证据 |
| TB-14 | P1 | 已验证 | 工具已经写入但整轮回执丢失时不能自动判断结果 | 仍需要人工复核写入结果 | `reconcile_uncertain` 持久化一次性人工复核并禁止重放 |
| TB-15 | P2 | 开放 | 当前只有一组真实对照，不能判断自动接棒的长期收益 | 无法证明节省时间或 Token | CH-05 扩大样本 |
| TB-16 | P2 | 已关闭 | 项目此前没有 Git 仓库 | 阶段变更缺少提交边界 | 已建立 Git 仓库并提交基线和 CH-06 实现 |
| TB-17 | P0 | 已关闭 | CH-06 需要在工具执行中达到阈值后自动排空，不能等用户临时确认 | 全自动长任务核心路径已通过当前范围验收 | 06-A 至 06-G 验收通过，桌面端继续手动模式 |
| TB-18 | P1 | 已验证边界 | Codex app-server 有生命周期和沙箱控制，但尚未发现可附着现有 Codex 桌面应用的受支持桥接 | 不能把 app-server 能力直接宣称为桌面端自动接棒 | `scripts/codex_appserver_lifecycle_probe.py`、`docs/evidence/codex-appserver-lifecycle.json`；桌面端保持手动回退 |
| TB-19 | P1 | 已验证边界 | 真实 app-server turn 需要网络访问 Codex 后端，受限环境会报 `workspace routing discovery failed` | 受限环境只能做协议检查，不能宣称真实模型接棒成功 | `scripts/codex_desktop_trial.py` 在隔离项目重跑通过；无网络时仍按能力缺失回退手动 |
| TB-20 | P0 | 已验证边界 | 公开 `codex queue` 和 `thread/loaded/list` 能操作或列出 app-server 线程，但没有证明外部客户端可以附着现有 Codex Desktop 所拥有的线程 | 不能自动接管现有桌面会话或转移写入权 | `scripts/codex_desktop_bridge_probe.py`、`docs/evidence/codex-desktop-public-bridge.json`；继续手动回退 |
| TB-21 | P1 | 已实现检测 | Remote Control daemon-managed 运行时的最低版本线按公开 0.131.0 版本切换实现，当前 CLI 0.177.4、managed app-server 0.167.2 均通过版本检查 | 版本通过仍不代表现有 Desktop 线程可附着，当前 Remote Control 连接仍报错 | `threadbaton/codex_desktop.py`、`docs/evidence/codex-desktop-public-bridge.json`；等待公开附着契约 |
| TB-22 | P1 | 已验证边界 | `codex doctor --json` 显示 Desktop 正在运行，但没有记录桌面 app-server handshake | 不能把 Desktop 进程存在误判成公开桥接已建立 | `desktop_handshake_capability`、`docs/evidence/codex-desktop-public-bridge.json`；继续手动回退 |
| TB-23 | P1 | 已验证边界 | 对齐到 CLI 0.177.4 后，`remote-control pair --json` 可返回短期配对能力，但 `remote-control start --json` 仍报告连接错误 | 配对成功不能证明现有 Desktop 线程可发现、附着或转移写入权 | `scripts/codex_remote_control_probe.py`、`docs/evidence/codex-remote-control-probe.json`；继续手动回退 |
| TB-24 | P0 | 已修复并验收 | 新会话可能落到项目外的 projectless Documents 目录，不能仅凭线程创建成功继续写入 | 错误工作区会让交接上下文和实际文件分离 | `threadbaton/codex_session.py` 的项目 ID、绝对路径和 Git 根目录硬门槛；`tests/test_codex_session.py`、`tests/test_desktop_handoff.py`；`docs/evidence/codex-native-fresh-session.json` 的 `failure_recovery` |
| TB-25 | P0 | 已验证边界 | 私有线程未在 Desktop 窗口打开时，队列初始值为 `undefined` 会被 `handoff_thread` 误判为 `pending composer state`。打开线程后重试可成功中断运行中的 turn，但宿主会迁移到新的 `.codex/worktrees/...` 路径 | pending composer 阻塞已找到可复现的规避顺序，宿主强制停写回执已取得，但目的工作区不等于原项目，项目绑定硬门槛仍阻止写入权转移 | `docs/evidence/codex-desktop-private-session-acceptance.json`、`docs/evidence/codex-desktop-handoff-semantics.json`；打开线程后 `HOST_INTERRUPTED_OPENED_PROBE` 通过，项目路径校验失败后回退手动 |
| TB-26 | P0 | 已验证边界 | 原生 `create_thread(target=project, environment=local)` 可以在原项目直接创建新线程，`send_message_to_thread` 可直接投递交接消息，项目绑定、只读核对和核对后的最小写入均通过 | 直接 Local 路径绕开了 worktree 迁移，但没有宿主级停止旧线程的 API。旧线程运行时不能授予写入权，必须停在手动回退；本次仅在协作停止后验证写入租约 | `docs/evidence/codex-desktop-direct-local-session.json`；projectId、cwd、Git 根目录一致，`DIRECT_LOCAL_READONLY_ACK` 和 `DIRECT_LOCAL_WRITE_ACK` 通过，强制停写保持未通过 |
| TB-27 | P0 | 已验证边界 | Codex app-server 协议存在 `turn/interrupt(threadId, turnId)`，但独立启动的 app-server 无法看到 Desktop 宿主拥有的私有线程，返回 `thread not found` | 协议方法不能直接用于真实 Desktop 私有线程，直接 Local 创建和消息投递仍缺宿主级强制停写，自动接棒必须保持手动回退 | `docs/evidence/codex-desktop-native-turn-interrupt.json`；真实 Desktop thread/turn ID、同一 CODEX_HOME 独立协议探针和原始错误已记录 |
| TB-28 | P0 | 已验证边界 | Desktop 宿主的 `codex-app-tools` 通道只发布 `create_thread`、`send_message_to_thread`、`handoff_thread` 等线程工具，没有直接 `turn/interrupt`、`cancel_turn` 或 `stop_thread` 工具。通道是宿主绑定的 framed pipe，外部独立 app-server 无法替代它 | 当前没有不迁移 checkout 的宿主强制停写调用。自动接棒必须等待 Desktop 暴露原生中断工具，现阶段继续手动回退 | `docs/evidence/codex-desktop-host-tool-channel.json`、`threadbaton/codex_desktop.py`；工具目录枚举和真实 thread/turn 探针均记录 |

## 新问题登记模板

```text
编号：
发现日期：
发现环境：
优先级：
问题描述：
复现步骤：
预期：
实际：
影响：
临时降级：
修复方案：
需要重新验收的项目：
状态：
证据：
```
