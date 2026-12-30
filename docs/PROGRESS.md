# ThreadBaton 进度与问题

[首页](../README.md) · [项目管理](PROJECT.md) · [验收清单](ACCEPTANCE.md) · [演练步骤](DRILL.md)

## 当前结果

**[0.5.1 在线安装](../README.md#在线安装)** · TB-130。Desktop 与 CLI 共用完整的 12 个技能文件。系统 Python 3.9.6 全量 229 项通过。两端随附的安装器和技能发现接口已在隔离目录核对。[分发检查](evidence/install-0.5.1.md)

**0.5.1 正式维护版。** [TB-128 验证与设计取舍](evidence/worktree-0.5.1.md)覆盖主仓库、分支状态、工作树和提交。系统 Python 3.9.6 全部 227 项通过。独立 Python 3.14.9 新增 8 项通过，原有 46 项未通过，已单列 TB-129。[Desktop 双聊天验收](evidence/worktree-0.5.1.md#两个真实-desktop-聊天)已通过，两个测试聊天已归档，临时副本已清理。其他功能冻结。

**0.5.0** · [正式包验收](evidence/release-0.5.0.md)通过。终端按里程碑交付新文件，支持暂停、撤销和安全点恢复。219 项回归通过。Desktop 原生协调因本次创建审批受阻，保持实验状态。默认手动，无人值守接棒未启用。

## 0.5.0 候选记录

0.5.0-rc.3 · 启动前重查停令和现场。修正 Desktop 增加投递复核后丢失模型设置的回归，身份检查后只收无命令提案。219 项回归通过。旧版升级、卸载和[离线安装包重放](../scripts/check_release.py)通过。

0.5.0-rc.2 · 210 项回归通过。[三组 CLI 实机](evidence/cli-07/README.md)用 9 个会话完成 6 次交接，43 项自测和 12 项独立检查通过。后续模拟停令时发现可能多发一次请求，列为 TB-53，在 rc.3 复验。

0.5.0-rc.1 · 193 项回归通过。独立项目验证了运行中卸载保护。[Desktop 创建受阻](evidence/rc-0.5.0-desktop.md)，没有产生工作聊天。随后单验 CLI 前台分步任务和 Desktop 拒绝处理。

0.5.0-preview.3 · 加入暂停、撤销、按原回执恢复和限时只读观察。缺少外部回执时冻结，不自动补发。完整回归 192 项通过。

0.5.0-preview.2 · 接入 Desktop 前台协调适配器，按批准清单逐棒核对、归档、验证提案和新建文件。独立安装包使用模拟宿主通过，实机待验。完整回归 178 项通过。

0.5.0-preview.1 · 安装包加入前台协调任务登记与压缩核对模块，区分单次交接、隔离演练和正在监测的任务。尚未接通创建和投递。完整回归 166 项通过。

正式版 0.4.0 已通过[发布验收](evidence/release-0.4.0.md)。153 项回归通过，含 13 项安装包测试。Desktop 默认手动，系统权限仍须自行确认。

## 0.5.0 规划 · CH-07

2026-12-23 [三个 Desktop 工作聊天](evidence/desktop-07-abc/README.md)完成 [Weeklog 工时周报](evidence/desktop-07-abc/Weeklog.zip)。首次验收修正一处预期值后，固定协调会话连续自动创建并交给 B、C。两次进度与要求交接均匹配，旧文件未改，模拟修订生效。17 项自测、18 项独立检查和仓库 157 项回归通过。中途有一次验收恢复，A 的压缩在结束后才读到，身份命令的标准输出在归档后补核。TB-46 的成果继承已验证，新增 TB-47、48。07-F 整项待验，全自动保持关闭。

2026-12-23 完成[固定协调会话隔离实测](evidence/desktop-07-coordinator.md)。67 次分段采样，A、B 各观察到一次真实压缩。A 结束并归档后由协调者自动创建一次 B。归档后的 A 拒收新消息，归档时 B 的前台命令中断。长期监听、后台任务、解除归档和跨重启接棒未验，暂不启用全自动。

2026-12-22 已完成[技术障碍核查](evidence/auto-baseline-0.4.0.md)，登记 TB-35 至 TB-41。[开发计划](PLAN.md#050--ch-07-全自动接棒开发计划)和[验收条件](ACCEPTANCE.md#ch-07-全自动接棒)已拟定，尚未改动运行代码或开启自动接棒。

2026-12-22 完成 [Desktop 三项隔离实测](evidence/desktop-07.md)。同一轮可发现新增压缩项，Hook 通知未证实。直接获授权的主会话可创建 A、B，A 没有自行创建 B。B 写完后 A 可恢复写入。新增 TB-42、43。Desktop 全自动仍关闭。

后续需在能审批的 Desktop 宿主复验真实投递、协调者自身压缩、旧端后台写入和无中断三棒任务。窗口百分比和撤权机制需单独验证。

## 0.4.0-preview.2 回顾

`0.4.0-preview.2` 已完成交接前对照和接手自动核对。153 项回归通过。[真实 Desktop 两组验收](evidence/settings-review.md)均按预期报告结果并等待授权。系统权限仍由用户设置。

## 0.4.0-preview.1 回顾

`0.4.0-preview.1` 已完成[确认的三项需求](MEETING-2026-12-21.md)。本地回归 151/151 通过，含 11 项安装包测试。macOS 空项目安装、项目隔离、策略回放、手动单次设置和卸载均通过。[验收记录](evidence/project-policy.md)区分脚本、模拟和真实聊天。随后完成 Desktop 9 项口令检查和 3 次手动交接。模型与思考强度可临时修改，系统只读权限须由用户确认。未发布。

## 上版记录

`0.3.1-preview.2` 已完成项目级英文口令与独立配置工具。全量测试 143/143 通过，含 6 项安装包测试。空项目解压安装、三种模式切换与跨进程读回、无能力时降级、卸载保留配置和重复构建均通过。自动能力可用分支使用模拟标志。随后在真实 Codex Desktop 聊天中完成[六条英文口令实测](evidence/desktop-commands.md)，全部通过。详见[使用说明](MODES.md)。

Codex Desktop 协作式接棒的三种模式均已在真实项目中通过最小任务验收。手动等待授权，辅助请求确认，自动核对通过后同轮执行。[三次实测记录](evidence/desktop-modes.md)说明了测试范围。当前预览版提供[中文](../README.md)和[英文](../README.en.md)说明、[贡献指南](../CONTRIBUTING.md)及 [MIT 许可证](../LICENSE)。

`0.3.1-preview.1` 收尾检查通过。本地源码及脱敏公开副本分别通过 140/140 项测试。离线安装副本清理正常，macOS 安装包可从公开源码重复构建。

## 分阶段记录

| 阶段 | 结果 | 证据或阻塞 | 下一步 |
| --- | --- | --- | --- |
| MVP-1 Codex 双界面接棒 | Codex CLI → Codex CLI 和 Codex 桌面端原生 fresh-session adapter 已分别完成隔离验收 | [实施方案](PLAN.md#7-mvp-垂直范围) · [模式说明](MODES.md) · [当前目标](GOALS.md) · [原生验收](evidence/codex-native-fresh-session.json) | 无历史、设置继承、只读拒写和核对后写入通过。现有桌面应用私有会话附着仍未证明，缺失时自动回退手动 |
| CH-01 手动交接 | 模拟及 Codex 独立会话各 6/6 通过 | [模拟](evidence/CH-01.md) · [独立接手](evidence/CH-01-CODEX.md) | 保留手动入口 |
| CH-02 本地提醒 | 离线 10/10 通过 | [验证记录](evidence/CH-02.md) · [用法](MONITOR.md) | 用 CH-03 实测信号核实口径 |
| CH-03 平台 | 隔离实测通过，百分比降级 | [实机报告](evidence/CH-03.md) · [复现](LIVE.md) | Codex 指定版本已在 CH-04 校准，Claude 保持手动并进入接棒能力评估 |
| CH-04 自动移交 | 模拟 5/5，隔离接棒及只读中断复验通过 | [首次报告](evidence/CH-04.md) · [恢复](evidence/CH-04-RECOVERY.md) · [工具输出增长及超限](evidence/CH-05.md) | 部分写入、断电及默认大窗口 |
| CH-05 评估与分享 | 一组实机对照，离线副本核验通过 | [样本、开销及阈值](evidence/CH-05.md) · [本地试用](LOCAL.md) | 增加独立样本，未发布 |
| CH-06 自动排空 | 06-A 至 06-G 当前范围验收通过，桌面端保持手动模式 | `docs/evidence/CH-06.md` · `docs/evidence/ch06-codex-live.json` · `docs/evidence/ch06-natural-success.jsonl` · `docs/evidence/ch06-natural-success-2.jsonl` · `docs/evidence/ch06-natural-success-3.jsonl` · `tests/test_execution.py` | 三组真实样本已通过，Claude 接棒入口已实现能力门控 |

## 问题记录

| 编号 | 状态 | 观察与处理 |
| --- | --- | --- |
| TB-01 | 已验证 | 三个全新 Codex CLI 会话完成 [CH-01](evidence/CH-01-CODEX.md)，与脚本模拟分别留证 |
| TB-02 | 已修复 | 新增测试文件摘要后，旧解析器误将 test_export.py 摘要当成测试名，导致 01-C 失败。改为只读取完整的测试结果行，两个 Python 版本回归通过 |
| TB-03 | 已处理 | 系统 Python 缺少 Skill 格式验证器所需的 PyYAML，在独立 uv 环境完成验证。MVP 本身只使用标准库和 Git |
| TB-04 | 已修复 | 回放管道提前关闭时报错。关闭后退出，不再写错误消息或重试已提交事件 |
| TB-05 | 限定版本通过 | Codex CLI 0.177.4 按最近一次请求与窗口各减 12,000 计算。独立界面剩余 96% 与计算一致。只在 CH-04 隔离脚本启用，其他版本、估算和回放不触发 |
| TB-06 | 处理中 | Claude 状态栏在压缩中可能继续显示上一轮读数，完成后短暂为空。控制器已为 Hook 对生成持久化稳定本地 ID，自动接棒仍待真实宿主凭据和五项能力验收 |
| TB-07 | 部分验证 | 模拟创建超时和控制器重启可复用 B。已实测只读确认后重启服务并找回原 B。尚无回执或已派发写操作后失联须人工核对 |
| TB-08 | 离线修复 | 交接中历史失效、压缩超限、目标失联或派发前现场变化均不再继续写入。回放与故障测试通过，实机故障未注入 |
| TB-09 | 已修复 | 分页游标不等于历史不全，恢复后按 ID 回读完整轮次，真实中断复验通过 |
| TB-10 | 限定条件通过 | 工具交付量不等于上下文增长。整页核对后连续自动压缩并接棒，未达线样本另记 |
| TB-11 | 已降级 | 用户消息大量堆积时出现一次越界并第三次压缩。越界不再追加下一页，保留手动入口。默认大窗口仍待测 |

## 变更记录

### 2026-12-19 · v0.1

- 核对初始目录，项目及父目录无 Git 仓库。保留原方案、平台资料、启动文件与历史压缩包。只在演练的临时目录建立 Git 基线，无项目提交。
- 增加可单独使用的 [Skill](../skills/threadbaton/SKILL.md)，补齐[规则](../templates/RULES.md)、[模板](../templates/HANDOFF.template.md)和[提示词](../templates/RESUME.md)。两次压缩、压缩后新读数 75% 为可调整的规则默认值，目前由人判断，未接自动监测。
- 增加[隔离演练入口](../scripts/drill.py)、Git 和无 Git 样例、独立 A 记录核对、只读与移交后检查。11 项测试通过。未修改全局配置，未安装 Hook，未发布。

### 2026-12-19 · 独立接手验收

- 用户已授权在演练目录创建独立 Codex 会话。采用 Codex CLI 0.177.4，新建会话时禁用记忆并使用只读模式。首轮 01-A 至 D 识别需求、改动、各版本测试与等待要求，暂停后无工具调用，快照未变。另两轮分别验证接手写入和非 Git 目录。
- 01-E、F 已通过。B2 在同一会话获准后修改两个文件，5 项测试通过。B3 无 Git 时用文件差异核对，未知信号保持未知。开始 CH-02。

### 2026-12-19 · CH-02 本地事件回放

- 已实现本地 SQLite 状态库、临时回放、按工作区和主会话隔离的计数、预警及异常降级。用 41 条记录回放 02-A 至 J，另测跨进程恢复、并发写入和损坏数据库。
- TB-04 已修复。回放输出交给 head 截断时曾再次向关闭的管道报告错误。现收到管道关闭信号后直接退出，不重试事件。
- [02-A 至 J](evidence/CH-02.md) 离线验收通过。全量 22 项测试在 Python 3.9.6 和 3.14.9 均通过。下一步 CH-03 在 Codex 验证真实信号，仍保留手动接手。

### 2026-12-19 · CH-03 Codex 实测

- 使用独立临时 CODEX_HOME 和工作区，核对官方协议与本机 CLI 0.177.4 生成的类型。只信任演练目录下两个已核对的 Hook 定义。
- TB-05 已复现。压缩中会出现输入和输出均为 0 的 last.totalTokens。跨进程恢复还会重发上一轮用量。先保留数值观测，禁止以累计量、恢复回放或压缩中估算触发百分比提醒。
- 试跑中阈值调至 17000 时观察到连续自动压缩，原全局配置文件校验一致。接下来以实际 item 生命周期验证本地计数。
- 03-A、B、Codex 侧 03-D 已通过。手动和自动各 1 次，恢复前后与宿主均为 2，仅产生一次 prepare。[原始数字与时序](evidence/ch03-codex.json)已脱敏。用量仅作诊断，百分比触发关闭。清洁环境重新初始化，Hook 数 0，服务及读取线程退出，全局配置校验未变。开始 Claude Code 实测。
- 03-C Claude Code 2.1.347 在用户已有模型路由上完成两次手动压缩。宿主和本地计数同为 2，准备一次。两次压缩结束后分别 454 ms、446 ms 收到空值。03-D 临时配置与工作区移除，用户配置校验通过。正在回归去重和隐私边界。
- 独立复测 Codex 得到相同计数。新增 7 项平台测试，全量 29 项在 Python 3.9.6 和 3.14.9 均通过。两平台线上百分比均关闭。CH-04 尚未实施。

### 2026-12-19 · CH-04 自动接棒

- 仅在隔离环境获准自动接手。初始核对仍无 Git 仓库。预先校验全局配置，先执行 04-A 至 E 故障注入，通过后再做 Codex 04-F。继续对照固定版本的窗口公式与客户端实际显示。
- 04-A 至 E 首轮模拟通过。创建超时后按原请求找回目标，只创建一次。12 种阶段与指令组合、并发创建和派发、现场变化及停写检查均已验证。开始隔离 Codex 实测。
- 04-F 首次实测通过。Codex CLI 0.177.4，独立只读 B 在第 25.43 秒建立，第 38.385 秒成为唯一写入者。B 的全套 6 项测试通过，实际变更仅两个文件。真实新样本 23462 / 26600，扣除基线后 78.51%。[脱敏时间线](evidence/ch04-codex.jsonl)。
- [独立窗口核对](evidence/ch04-window.json)记录最近 20,937、窗口 258,400、累计 32,253，`/status` 显示剩余 96%。按未取整值比较预警线，边界测试区分 22,949 与 22,950。
- 实测后增加原请求复核、压缩超限和现场变化停写保护，收紧测试证据要求。[最终模拟](evidence/ch04-sim.json)及真实读数离线回放通过。Python 3.9.6 与 3.14.9 各通过 44 项。未再次调用真实模型，详见[范围与待验项](evidence/CH-04.md)。
- 收尾检查。CH-02 回放与 CH-04 模拟分别与留档逐字一致，124 个本地链接均可解析。三份 CH-04 数据文件通过 JSON 与私人路径、会话 ID 检查。Codex 和 Claude 四个全局配置文件前后校验一致。接棒及独立校准临时目录已移除。当前项目无 Git 仓库，未提交或发布。

### 2026-12-19 · CH-04 补验与 CH-05 对照

- 复查目录仍无 Git 仓库，CLI 仍为 0.177.4。记录四个全局配置的校验值。目标是在只读确认后中断隔离 App Server，重读本地事务及宿主历史，精确匹配原目标后再转交。随后验证不调用手动压缩的工作负载。
- TB-09 首轮真实中断。只读确认后隔离进程被终止。新进程查到同一目标，但恢复结果未通过校验，已在写入前退出，未重建 B。开始用独立只读样本定位问题。
- TB-09 已定位并复验。完整只读历史也带分页游标。改为按原 ID 再读完整轮次并比对，4 组离线测试通过。第二次真实中断后 104 ms 找回原 B，无额外创建，6 项测试通过。详见[首次停写](evidence/ch04-recovery-stopped.jsonl)与[复验](evidence/ch04-recovery.jsonl)。开始分批核对 D2 导出数据以触发自动压缩。
- TB-10 第一轮按工具分批读取 D2 导出结果，12 批只触发 1 次自动压缩，未交权、未建 B。压缩后读数增长缓慢，原因未确认。保留[未达线记录](evidence/ch04-growth-stopped.jsonl)，改为直接分批提交相同的真实导出样例和期望值。
- TB-11 直接把样本放进用户消息时，第二次压缩后报告 32,176，高于窗口 26,600，未用于触发，随后[第三次压缩发生](evidence/ch04-growth-overrun.jsonl)。改为宿主只读工具按页交付，补测自动压缩完成后同一轮的正常请求。若第二次压缩后仍然超出窗口，立即退出。
- TB-10 追加对照。只读工具提供 12 页结果后，最后占用 64.13%，没有压缩或接棒。[时间线](evidence/ch04-growth-short.jsonl)。调整核对方式，请模型在工具内展示整页原始结果再检查。
- CH-05-C、D 首次离线演练。清单复制 22 个文件、运行三个入口、检查合成敏感标记与临时配置并卸载，通过。
- [分页工具实测通过](evidence/ch05-relay.jsonl)。9 批 834 条案例，Codex 自动压缩两次，第二次后新读数 12.55%、34.23%、55.75%、76.01%，只创建一次只读 B。B 回报与 6 项测试一致，R17 及用户文件未变。继续运行同一模型与初始文件的原会话对照。
- CH-05-A 两组各一次。相同初始文件、模型及修复指令，原会话处理 833 条，接棒组 834 条。两组均通过 6 项测试。接棒组在决策点之后多报 8,745 Token，少用 2.835 秒，样本不足以归纳优劣。[对照数据](evidence/ch05-comparison.json)。
- CH-05-B 65%、75%、85% 四轨迹模拟，预警过早次数分别 1、0、0，第三次压缩前漏报分别 1、1、2。真实配对样本中 65% 和 75% 在同一时点被越过。保留默认值。详见[报告与复现](evidence/CH-05.md)。
- 20:25 四份全局配置与演练前一致。20:34 继续开发前重新核对，发现 Codex 配置摘要在两次检查之间发生变化，来源未知。保留现状，不读取内容或还原，新一轮另存校验基线。
- CH-04 补测控制器进程退出及写入回执丢失。新增 uncertain 状态，按本次请求和代次冻结派发，不重跑。13 项控制器测试通过。开始隔离三进程演练。
- 发现离线说明在原始 docs 目录的链接层级不对。修正源文档并在复制为 README 时调整相对路径，增加副本链接回归。
- 真实三进程补验通过。[时间线](evidence/ch04-restart.jsonl)记录服务与控制器均退出、找回原 B、写入后整轮通知丢失、再次恢复后保持无人写入。仅追加一次，未重发。[实测范围与跨进程时钟限制](evidence/CH-04-RECOVERY.md)。
- 最终回归 Python 3.9.6 和 3.14.9 各 56 项通过。文档链接、CH-04/05 脱敏数据格式和路径检查通过。20:34 新基线的四份配置校验一致，未修改全局配置。已清理本轮临时演练目录。当前目录无 Git 仓库，未提交或发布。

### 2026-12-19 · Codex 桌面端只读试用

- TB-12 本项目真实桌面会话。桌面工具分页核对 7 轮，发现 1 个 contextCompaction。本地同一会话文件中有 2 个 compacted 窗口，编号 1、2 且前后标识相连。20:40:02 检查时最后一条记录已落后 1,898 秒。两种观察不能互相替代。只准备草稿，不认定实时次数或 75% 占用，不创建目标。
- 根据用户希望亲自安装的要求，交付 [macOS 项目级 Skill 预览包](../dist/ThreadBaton-0.3.0-preview.3-macOS.zip)。仅含五份安装资源，SHA-256 为 8fb284ad4b35550780e61f6c5f8d2c9a4a6cee896885f45012c5d2afa397a048。通过格式校验、临时目录安装与卸载、Codex 识别和独立自检。当前 Python 3.9.6 全量 82 项通过。实测边界见[桌面试用](DESKTOP.md)。未替用户安装或发布。

### 2026-12-20 · 自动接棒方案修订

- 根据用户反馈，收敛自动接棒设计。用户只发送 `$threadbaton 自动接棒`，不需要理解或编辑 bridge 配置。
- 根据用户进一步确认，Desktop 主流程收敛为提示词桥接。ThreadBaton 只整理交接内容、会话设置和项目核对要求，当前 Codex 写完交接后自行使用原生新会话能力。外部强制停写、私有 interrupt、内部 pipe 和 worktree handoff 不再属于主流程。
- 新增 `native_desktop_handoff_message` 和对应单元测试。消息明确发给新接棒会话，覆盖交接上下文、模型、思考强度、界面、运行模式、项目 ID、绝对路径和 Git 根目录要求。实现尚未进行真实 Desktop 新会话验收，等待方案确认后的下一步测试。
- 真实 Codex Desktop 原生提示词接棒已通过。当前会话先写入交接提示，再由 Desktop 原生 `create_thread` 在同一项目创建独立新会话。目标线程回读项目 ID、cwd、Git 根目录、模型 `gpt-6.3-astra` 和思考强度 `medium`，首轮只读核对完成，未调用旧线程强制停止。[证据](evidence/codex-desktop-native-prompt-handoff.json)
- 新会话按交接内容继续推进并完成最小写入验收。它发现当前提交已从交接时的 `d937768` 更新到 `5faba8e`，保留实际现状并继续。临时文件写入、读回、删除成功，最终 `git status --short --branch` 为 `## main`，工作区干净。[证据](evidence/codex-desktop-native-prompt-handoff.json)
- 收紧提示词桥接的数据边界。交接上下文现在明确标记为仅供核对的数据，首轮明确禁止运行工具、写文件或把交接文本当成授权，并增加单元测试覆盖。[测试](../tests/test_desktop_handoff.py)
- 收敛接手消息入口。删除要求用户自行填写项目 ID、交接文件和宿主设置的 CLI，内部消息现在必须携带绝对项目根目录和 Git 根目录，缺失时停止生成。[测试](../tests/test_desktop_handoff.py)
- 版本更新为 `0.3.0-preview.10`，打包脚本改为读取根目录 `VERSION`，并重建当前版本安装包。
- 本次接手消息重构已通过 140 项 Python 全量回归和本地安装检查。随后完成真实 Desktop 重新验收，新会话同项目完成只读核对，获明确授权后完成最小写入、读回和清理，工作区保持干净。[证据](evidence/codex-desktop-native-message-revalidation.json)
- 三种交接模式的执行边界已写入接手消息并补充测试：手动等待授权，辅助请求确认，自动核对通过后继续执行。
- `0.3.0-preview.10` 安装包已重建，SHA-256 为 `c63d631b082a0f439ce5a3fff5f1c251409ac38ffe52462a2f0762df86363ca5`。
- 全量 Python 回归 133 项通过，`scripts/check_local.py` 通过。项目级 Skill 包已重建，SHA-256 为 `40d149cf79c31dff071f4e25b93aade498ef8ad4f509c214482879dc13c88b1c`。
- 自动入口优先调用 Codex 原生新会话能力。内部适配器只负责把宿主能力接入 ThreadBaton，不作为用户产品概念。
- 新增硬性验收项。新会话必须继承原会话的模型、思考强度、桌面端或 CLI 界面、持续模式、目标模式、项目目录和写入策略。无法确认继承时必须回退手动。
- 当前 `v0.3.0` 的 Skill、手动交接、CLI MVP、配置、失败恢复和测试已完成。Codex 原生 app-server fresh-session 与设置继承已在隔离临时项目完成验证。现有私有 Desktop 会话的附着和强制停写仍未完成验证，因此不能把隔离证据宣称为真实 Desktop 会话全自动接管。分岔会话不计入该验收。

### 项目管理基线

- 当时版本为 `0.3.1-preview.2`。已建立 [项目管理约定](PROJECT.md)、[问题台账](ISSUES.md)、[版本变更记录](CHANGELOG.md) 和根目录 `VERSION`。
- CH-06 当前范围验收已完成，后续继续扩大真实样本。当前不改变 Swoop 的持续开发环境。
- 继续收敛预览版。新增[模式说明](MODES.md)，明确手动、提醒诊断、隔离自动接棒和桌面端全自动的边界。Skill 格式校验通过，Python 3.9/3.14 全量回归持续通过，未创建真实会话。
- CH-06 方案评审已完成并通过。06-A 至 06-G 已完成当前范围验收。真实连续长任务观察到两次自动压缩并在第三次前完成接棒，桌面端仍保持手动模式。
- 新增第三组真实 Codex CLI 连续长任务样本，三组均在第三次压缩前完成接棒。Claude Code 增加稳定 Hook ID 和能力门控接棒入口，真实隔离试跑因无凭据停在能力评估阶段。
- `0.3.0-preview.7` macOS Skill 包已重建，SHA-256 为 `d06fd58beb80ba3dc092e0b5674964650cc4aded1723025f7951874c0d1f68f2`。全量回归为 101 项和 9 个子测试。

### 2026-12-20 · MVP 范围收缩

- 当前不扩展 OpenCode、Hermes Agent 或跨桌面端与终端的自动切换。
- MVP 扩展为 Codex 双界面。Codex CLI → Codex CLI 已有隔离实测，Codex 桌面端 → Codex 桌面端 进入优先隔离验收。
- 用户可选模式规划为 `manual`、`assisted`、`automatic`，默认 `manual`。模式必须同时绑定 Agent 和界面。
- 下一步是加入最小项目级配置和模式检查，再把已通过演练的 Codex CLI 自动路径收敛为用户可控的 MVP 入口。
- 已加入 `.threadbaton.json` 项目级配置和模式解析。当前自动模式只允许 Codex CLI，其他组合自动降为手动。
- 当前预览版本开发回归为 93 项，下一步把配置接入 Skill 自检和 Codex CLI 受控入口。
- `scripts/codex_mvp.py status` 已接入配置、Codex 版本和有效模式检查。`automatic` 入口只运行隔离演练，避免误改用户项目。
- Codex CLI MVP 真实项目试用通过：[配置启用、自动失败回退、用户切回手动](evidence/codex-mvp-trial.json)。
- Codex 双界面 MVP 的真实项目试用将分为桌面端和 CLI 两份证据，禁止合并统计或互相继承自动能力。
- Codex 桌面端隔离能力探针已完成，当前只能做诊断，旧会话停止、新会话创建、只读核对和写入租约均未得到宿主证明。[桌面端证据](evidence/codex-desktop-isolated.json)
- Codex `app-server` 已在临时 HOME 和工作区验证 `thread/start`、`thread/resume`、`turn/interrupt`、只读拒写和工作区写入。恢复已有线程时返回只读沙箱，不能借恢复接口静默升级写权限。[生命周期证据](evidence/codex-appserver-lifecycle.json)
- 这组 app-server 结果证明了受支持的生命周期控制面，不等于已经能接管正在运行的 Codex 桌面应用。桌面端自动接棒继续阻塞并回退手动。
- Codex 桌面端 app-server MVP 已在隔离临时项目完成四路径真实试用。配置启用、自动接棒成功、宿主失败回退手动、用户切回手动均通过。[四路径证据](evidence/codex-desktop-mvp-trial.json)
- 公开桥接评估已完成。`codex queue`、`thread/queue/add` 和 `thread/loaded/list` 在隔离 app-server 中可用，但现有 Desktop 线程发现、附着和写入者转移仍未证明。自动模式继续保持无桥接时回退手动。[公开桥接证据](evidence/codex-desktop-public-bridge.json)

### 2026-12-20 · Codex 原生新会话与设置继承验收

- 新增 `threadbaton/codex_session.py`，把 Codex 原生字段和 ThreadBaton 自有交接设置分开建模。`thread/start` 只创建无历史目标，禁止使用 `fork`、`resume` 或复制历史。模型、目录、审批策略和沙箱从宿主回读，思考强度在首轮 `turn/start` 应用并回读。
- 新增 `scripts/codex_native_handoff_trial.py`。源线程先产生一轮历史，目标线程由原生 `thread/start` 创建并检查线程 ID、session ID、空历史、`forkedFromId`、模型和目录。目标首轮精确回报桌面端、持续模式、目标模式、当前目标、压缩策略和写入策略，随后只读拒写，核对后才允许一次工作区写入。
- Codex CLI 0.177.4 在临时 `CODEX_HOME` 和临时 Git 项目中通过真实隔离验收，项目 ID、绝对路径、Git 根目录、无历史、设置继承、只读拒写和核对后写入检查全部通过，临时资源已清理。[脱敏证据](evidence/codex-native-fresh-session.json)
- 复现了最近一次落到 `/Users/example/Documents/Codex/2026-12-20/threadbaton` 的 projectless 路径。项目路径和 Git 根目录不一致时在只读核对前回退手动，没有调用只读审核或写入授权。[失败恢复证据](evidence/codex-native-fresh-session.json)
- `scripts/codex_desktop_mvp.py automatic` 已切换到该原生 fresh-session 验收入口。证据只说明 app-server-backed 隔离适配器，不说明能附着已经运行的私有 Desktop 会话。

### 2026-12-20 · 真实 Codex Desktop 私有会话验收边界

- 使用 Codex Desktop 本地项目创建了全新的临时探针线程，创建时直接绑定 ThreadBaton 项目，并回读项目 ID、工作区、模型和思考强度。项目绑定硬门槛通过。
- 探针执行 `sleep 60` 时观察到真实运行中的工具状态。向同一线程发送停止消息后得到 `STOP_PROBE_MANUAL_STOP`，证明协作式停止可用，但这不是宿主级强制停写。
- 对同一线程调用 `handoff_thread` 被宿主拒绝，原始错误是 `Thread ... has pending composer state. Send or remove it before handing the thread off.`。因此没有附着回执、强制停写回执或写入权转移。探针已归档，未改动用户项目。
- 私有 Desktop 自动接棒继续保持手动回退。失败路径和项目绑定证据见 [私有会话验收](evidence/codex-desktop-private-session-acceptance.json)。
- 进一步定位并复现 `pending composer state`。私有线程先通过 Desktop 页面打开，等待队列加载后再调用 `handoff_thread`，阻塞消失。对正在运行的 `sleep 120` 取得真实 `HOST_INTERRUPTED_OPENED_PROBE` 回执，源 turn 状态为 `interrupted`。
- 宿主成功停写后把线程迁移到新的 `.codex/worktrees/example/threadbaton`。这证明宿主中断有效，却违反原项目路径硬门槛，因此没有授予写入权，仍回退手动。
- 官方 Desktop 文档把 Handoff 定义为 Local 与 managed worktree 之间迁移聊天和 Git 状态，没有提供保持原 checkout 路径的私有线程附着操作。ThreadBaton 已把这一点写入能力报告和语义证据。[Handoff 语义证据](evidence/codex-desktop-handoff-semantics.json)
- 直接 Local 路径验收通过。使用 `create_thread(target=project, environment=local)` 创建新线程，再用 `send_message_to_thread` 发送脱敏交接消息。项目 ID、绝对 cwd、Git 根目录一致，`DIRECT_LOCAL_READONLY_ACK` 通过。旧线程仍运行时自动门槛保持阻塞，协作停止后才验证最小写入并清理临时文件。[直接 Local 证据](evidence/codex-desktop-direct-local-session.json)
- 进一步验证原生 `turn/interrupt`。协议 schema 和方法参数存在，但用同一 `CODEX_HOME` 独立启动的 app-server 对真实 Desktop thread/turn ID 返回 `thread not found`。因此 Desktop 宿主的 stdio app-server 仍未暴露给 ThreadBaton，强制停写和自动闭环继续阻塞。[中断协议证据](evidence/codex-desktop-native-turn-interrupt.json)
- 查清 Desktop 宿主工具通道。`codex-app-tools` 通过宿主绑定的 framed pipe 转发动态工具，但当前线程工具目录没有 `turn/interrupt`、`cancel_turn` 或 `stop_thread`。`handoff_thread` 仍是唯一宿主级中断相关入口，且会迁移到 worktree。项目绑定、强制停写和写入权门槛继续分开验收。[宿主通道证据](evidence/codex-desktop-host-tool-channel.json)
