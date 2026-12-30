# ThreadBaton 问题台账

状态使用 `开放`、`处理中`、`已验证`、`已降级`、`已关闭`。优先级使用 `P0` 至 `P3`。

| 编号 | 优先级 | 状态 | 问题 | 影响 | 处理和证据 |
| --- | --- | --- | --- | --- | --- |
| TB-130 | P1 | 已验证 | 从 v0.5.1 标签的源码子目录安装仅复制 4 个文件 | 显示安装成功，自检却缺少 store.py 等 8 个模块 | [主分支提供完整安装目录](evidence/install-0.5.1.md)，保留发布 ZIP |
| TB-129 | P2 | 已记录，范围外 | 本机独立发行版 Python 3.14.9 的前台协调无法打开 SQLite 库 | 0.5.0 和 0.5.1 有相同 46 项未通过 | [基线对比](evidence/worktree-0.5.1.md)。本机系统 Python 3.9.6 全量通过。冻结前台协调，不在本补丁改动 |
| TB-128 | P1 | 已验证 | 分支和工作区依靠文字描述，同一提交可出现在不同分支或关联工作树 | 可能在错误的副本接手，漏掉原工作树的本地改动 | [0.5.1 专项核对](evidence/worktree-0.5.1.md)在准备和接手时读取当前工作树、主仓库、分支状态和提交，发生差异时停下 |
| TB-54 | P0 | 已降级 | Desktop 模拟工作轮中，额外命令正常退出仍能拿到 proposed | 不能仅依赖“只读”提示和退出码判断没有越界 | rc.3 [模拟拒收通过](../tests/test_coordinator.py)。只允许初始身份命令，协调者传递按摘要核实的前序文件。拒收不能替代系统只读或撤权 |
| TB-53 | P0 | 已验证 | rc.2 的启动登记与执行间可收到停止请求 | 在进度回调发停令的离线反例中仍调用模拟进程 1 次，写文件 0 次 | rc.3 [离线回归](../tests/test_cli_relay.py)在启动前核准停令和工作区，复验同一场景 0 次请求、0 次写入。Desktop 投递前复核，不能撤回已发操作 |
| TB-52 | P0 | 已验证 | 安装版尚无可独立运行的 CLI 前台接棒入口 | Desktop 受阻时没有经实测的同界面分步交付路径 | [rc.2 三组实机](evidence/cli-07/README.md)完成，限终端单独选择的分步任务，不接管 Desktop。停止竞态见 TB-53 |
| TB-51 | P0 | 已降级 | Desktop 原生创建工具在本次会话拒绝审批，命令审批状态无法预测 | 没有首次创建回执，协调者停在创建中 | [rc.1 实测](evidence/rc-0.5.0-desktop.md)。rc.2 模拟明确拒绝和未知回执通过，原生创建仍受阻，保留手动 |
| TB-50 | P0 | 已验证 | 前台协调者执行中可能暂停、重启或重复投递 | 任务或写入被重复执行 | [前台回归](evidence/release-0.5.0.md)覆盖暂停、撤权、丢失回执、停止后晚到结果及运行中卸载保护。未知结果仍需人工结清 |
| TB-49 | P0 | 已降级 | Desktop 不能替工作会话设定强制只读 | 旧会话仍可能自行写入 | 前台只接收无命令提案。模拟验证归档回读、额外动作和变动拒收。实机创建受阻，不能证明撤权。见 TB-51、54 |
| TB-48 | P0 | 处理中 | 三棒试验中身份命令的输出实际在 output.text，临时协调程序读取了可选的 aggregatedOutput | 缺失输出时仍可能通过该项核对 | [归档回查](evidence/desktop-07-abc/README.md)与 30 条离线反例。安装版已强制核对未截断的三行原始输出，等待 Desktop 实机重验 |
| TB-47 | P0 | 开放 | 协调者自身压缩附近，连续两次采样相隔 103.8 秒，A 的压缩在结束后才被发现 | 可能错过停止或交接时机 | [三棒时间线](evidence/desktop-07-abc/timeline.json)。尚未确认原因。验收 07-B、E、F 须覆盖协调者压缩、暂停、恢复和过期读数，失去观测时停止继续授权 |
| TB-46 | P0 | 已验证 | 在固定协调者的隔离试验中核对两跳需求、进度和前序代码 | 可能按旧要求开发或重复改写 | [A → B → C](evidence/desktop-07-abc/README.md) 完成。修正一处验收期望后两跳自动完成，未补发工作。仅证实成果继承。全程无中断、自然触发及安全交接仍按 07-F、TB-40、47、48 待验 |
| TB-44 | P1 | 开放 | 创建回执已返回但首次项目聊天列表没有 A，随后才出现 | 可能误判失败或重复创建 | [固定协调实测](evidence/desktop-07-coordinator.md)。按原 ID 有界只读重查，查不到时冻结。验收 07-D、E |
| TB-45 | P0 | 开放 | 归档能拒绝再投递，也可能中断正在写入的前台命令。后台进程和解除归档未测 | 可能留下部分结果或恢复旧端写入 | [前台对照](evidence/desktop-07-coordinator.md)。正常路径先等操作结算，再归档回读。复验 07-C、E、F |
| TB-42 | P0 | 开放 | Desktop 原生创建的 A、B 均标记 agent_created_thread，旧诊断返回 wrong_scope | 接手后的新根会话可能无法继续计数 | [实测](evidence/desktop-07.md)。仅凭请求绑定、项目回读和独立会话证据识别接手根，拒绝普通子会话。复验 07-B、D、F |
| TB-43 | P1 | 开放 | 已反馈审核，独立 hooks/list 仍显示两个临时 Hook 未获信任，聊天无回执 | 无法判断受信后的实际通知效果 | [实测](evidence/desktop-07.md)。分开核对项目受信、Hook 受信、就绪标记和随机回执，未通过时只做主动查询。复验 07-B |
| TB-35 | P0 | 已验证 | 安装版用原生能力参数，源码用 app-server 可用性或 CLI 版本判断自动模式 | 用户可能误以为本次任务已有人持续监测并能安全接棒 | [0.4.0 复现](evidence/auto-baseline-0.4.0.md)。0.5.0 分开报告偏好、单次交接、隔离演练和前台登记，缺证据不报告后台监控已启用 |
| TB-36 | P0 | 开放 | Desktop 缺可信压缩序列、已校准的新窗口读数及同轮触发验证 | 可能漏换、重复换或第三次压缩后才换 | 关联 TB-05、11、12。先做只观察试验，无法核实时禁用自动触发。验收 07-B |
| TB-37 | P0 | 开放 | Desktop 中转述授权未触发创建，B 实际可写，A 结束后仍能恢复写入 | 可能越权、双写或投错项目 | [真实反例](evidence/desktop-07.md)。关联 TB-24 至 28、33。宿主权限、项目身份和写入隔离缺任一项保留手动。验收 07-C、D |
| TB-38 | P0 | 开放 | 部分探针把请求受理、自填标识或文件不存在当成执行证据 | 可能错误放行自动写入 | [核查记录](evidence/auto-baseline-0.4.0.md)；加入实际拒写、终态及错项目反例。验收 07-C、D |
| TB-39 | P0 | 开放 | 预警落库与交接派发分离，演练宿主只在内存保存请求绑定 | 崩溃后可能漏接或无法证明目标唯一 | 关联 TB-07、14。待处理动作与事件同事务，结果不明冻结。验收 07-E |
| TB-40 | P0 | 开放 | 普通工具结算、调用方代次、连续换棒与无进展保护未共同验证 | 首次成功后仍可能卡住或误收旧端操作 | 统一两条阈值入口，验证 A → B → C 和旧代迟到请求。验收 07-C、F |
| TB-41 | P1 | 已降级 | macOS Skill 包不含持续监测或接棒执行组件，CLI 入口仅演练 | 源码测试无法证明安装后能自动工作 | [安装包验收](evidence/release-0.5.0.md)覆盖终端分步任务、升级及卸载。Desktop 入口已打包，宿主审批受阻。不提供后台常驻 |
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
