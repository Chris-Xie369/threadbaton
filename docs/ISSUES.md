# ThreadBaton 问题台账

状态使用 `开放`、`处理中`、`已验证`、`已降级`、`已关闭`。优先级使用 `P0` 至 `P3`。

| 编号 | 优先级 | 状态 | 问题 | 影响 | 处理和证据 |
| --- | --- | --- | --- | --- | --- |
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
