# CH-07 开发前核查 · 自动接棒还缺什么

2026-12-22 · 本地 `f4afa1e` · 0.4.0 · macOS · `codex-cli 0.177.4`。本轮做了安装包离线复现、模拟能力输入、代码和接口核查。没有接入真实 Desktop 聊天、安装 Hook、运行长任务或改动日常配置。

## 一次交接能继续，谁会在正确时机发起它？

用 `ditto` 解压 [0.4.0 安装包](../../dist/ThreadBaton-0.4.0-macOS.zip)，在临时 HOME 和空目录安装。用 `python3 -IB .agents/skills/threadbaton/scripts/commands.py` 依次运行下表参数，每次附加 `--surface desktop`。四次配置值均为 automatic，计数、占用均为 null，原因均为 `no_verified_readings`。结束后用原包卸载并清理临时目录。

| 参数 | effective_mode | after_review | 观察 |
| --- | --- | --- | --- |
| `mode automatic` | manual | 未返回 | native_unverified |
| `handoff` | manual | wait | native_unverified |
| `handoff --native-available` | automatic | continue | 只改变参数，未接入宿主 |
| `review --native-available` | automatic | wait | settings_verified 为 false |

这复现了**单次交接策略**。没有创建会话或执行接手任务。单独 review 等待符合手动核对约定。安装清单见 [build_skill.py](../../scripts/build_skill.py)，五个 Skill 文件不含 monitor 和 relay。[口令实现](../../skills/threadbaton/scripts/commands.py)没有常驻事件源。

**源码模拟。** 用 mock 令 app_server_available 返回真，排队不可用、握手未附着、远控能力为空。调用 [resolve_mode](../../threadbaton/profile.py)，传入 Desktop、automatic、app-server，结果为 automatic，同时 [capability_report](../../threadbaton/codex_desktop.py) 的 private_desktop_attach 和 native_turn_interrupt_private_session 均为假。[mvp.py](../../threadbaton/mvp.py) 另列隔离演练范围，CLI 版本匹配时使用固定能力表。这些结果只足以选择演练入口。

## 历史实测能证明什么

| 证据 | 已观察 | 仍缺什么 |
| --- | --- | --- |
| [Desktop 三模式](desktop-modes.md)与[原项目新会话](codex-desktop-direct-local-session.json) | 指定模式后，接手端可分别等待、请求确认或同轮执行。原项目可直接建新会话，协作停写后能完成最小写入 | 无人工发起的压缩触发、旧端恢复后拒写、后台任务排空 |
| [Desktop 观测](../DESKTOP.md)与[设置核对](settings-review.md) | 历史和本地日志曾不一致。请求只读时实际仍可写，差异被发现 | 可持续核验的当前占用、目标在核对前确实只读 |
| [原生中断探针](codex-desktop-native-turn-interrupt.json)与[迁移实测](codex-desktop-handoff-semantics.json) | 独立服务查不到原 Desktop 线程。迁移式 Handoff 可中断，却会更换工作目录 | 保持原目录且能阻止旧写入的受支持能力 |
| [CLI 隔离验收](CH-06.md) | 06-C 在真实工具运行时注入阈值。06-E 三组自然长任务在第三次压缩前完成一次接棒 | 同一安装版本、同一连续任务中自然触发、带在途工具切换、再次接棒。不能外推到日常 Desktop |

## 需要补证的代码位置

以下均为静态检查，列出待验证风险。没有观察到真实用户项目发生双写。

- [生命周期探针](../../scripts/codex_appserver_lifecycle_probe.py) 收到中断 RPC 成功回复即返回。还需同一 thread 和 turn 的终态、子进程及旧端拒写证据。
- [新会话探针](../../scripts/codex_native_handoff_trial.py) 把旧端关闭写成固定真值，仅凭文件不存在判断拒写，未在拒写失败时拦住下一写入轮次，还从文件存在推断沙箱。[身份检查](../../threadbaton/codex_session.py) 可用请求中自填的 threadSource 替代宿主 projectId。保留历史结果，新增独立反例重测。
- [monitor.py](../../threadbaton/monitor.py) 持久化 warned 并返回动作，[演练程序](../../scripts/codex_relay.py) 随后调用 signal。二者之间退出可能丢动作。该程序和 [ch06_live.py](../../scripts/ch06_live.py) 仅用内存保存创建回执映射。
- [relay.py](../../threadbaton/relay.py) 的 start_tool 读取当前持有者，未核对实际调用方的身份与代次。finish_tool 只接收 threshold_seen。mark_threshold 与 signal 对 working_new、检查点和无进展次数的检查不一致。[窗口计量](../../threadbaton/window.py) 仅在指定 CLI 版本的成功轮次结束时交付样本，工具忙时能否及时得到可信信号须单测。
