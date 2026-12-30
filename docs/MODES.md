# ThreadBaton 模式说明

首次使用先看[在线安装](../README.md#在线安装)。日常使用请看[手动交接三步](../README.md#第一次使用)。终端分步任务需要单独批准。安装 Skill 不会启动后台服务。

| 模式 | 当前可用范围 | 触发方式 | 是否创建新聊天 | 适合场景 |
| --- | --- | --- | --- | --- |
| 手动交接 | Codex 桌面端、Codex CLI | 发送 `$threadbaton 准备交接` | 默认不开，可明确要求同项目 Desktop 代开 | 日常交接，默认手动 |
| 辅助交接 | Codex 桌面端、Codex CLI | 用户启用后记录状态并请求确认 | 用户确认 | 用户已经熟悉流程，仍希望保留确认 |
| 终端分步接棒 | 独立的 Codex CLI 项目 | 预览后用确认码启动 | 临时工作进程 | 先定里程碑，只新增明确列出的文件 |
| Desktop 协调（实验） | 具备原生审批和可核实历史的固定聊天 | 用户明确授权本次任务后发起 | 同一项目的独立聊天 | 受限试验，缺审批时保留手动 |
| 原生协作式接棒 | Codex CLI → Codex CLI、Codex 桌面端 → Codex 桌面端 | 当前会话按提示写交接并调用原生新会话 | 是 | ThreadBaton 负责提示和核对，不管理 Desktop 私有线程 |
| Claude Code、OpenCode | 仅提供[通用手动提示](../templates/RESUME.md)供尝试 | 复制文字 | 否 | 未验收原生交接 |
| 跨界面或跨 Agent | 未启用 | 无 | 否 | 后续适配器阶段 |

## 分支与工作树

0.5.1 只改普通交接。比如你在关联工作树里修复问题，另一个目录里也有一份相同提交的代码。新聊天必须打开原工作树的原项目目录，才能看到那里的未提交改动。两端都用新版，照常发送 `$threadbaton 准备交接` 和 `$threadbaton 只读接手`，保留两行核对数据。

- 旧端记录主仓库、实际项目和工作树、分支名或游离状态、完整提交号。新分支还没有提交时明确标注。只传目录指纹，分支名仍可见，分享前请检查。
- 新端从实际目录重读 Git。分支、提交、目录、工作树归属或会话设置对不上时停下。不会自动切换分支、迁移工作树或复制改动。请回原目录核实，旧版记录缺项时从原端重新准备。
- 已确认的非 Git 目录仍按版本和文件清单人工核对。Git 不可用或不支持所需命令时不能确认工作树。文件差异、在途工作和写入授权仍须单独核实。

## 前台分步接棒

把任务拆成几步，先核对每一步允许新建的文件，再一次启动。比如 A 写计费规则，B 做汇总，C 做命令行。每棒都会收到最新要求和前面几棒的成果。协调程序等上一棒退出，核对项目、检查结果并写入新文件，才会启动下一棒。已有文件不会被覆盖。

在有初始提交的独立 Git 项目安装 Skill，准备 Python 3.9+ 和已登录的 Codex CLI。系统 Python 3.9.6 已通过完整回归。独立发行版 Python 3.14.9 实测有前台协调数据库兼容问题，见 [TB-129](ISSUES.md)。先把下方内容保存为新的 `plan.json`。这个例子只检查语法，不执行生成的代码。

```json
{
  "goal": "用 Python 标准库将整数小时换成分钟。",
  "switch": "milestone",
  "check": "syntax",
  "steps": [
    {"task": "写 to_minutes(hours)，负数报 ValueError。", "files": ["minutes.py"]},
    {"task": "按已有实现写用法和两个例子。", "files": ["minutes-guide.md"]}
  ]
}
```

在项目终端选用已安装的脚本。下面示例使用在线个人安装。若使用项目 ZIP，第一行改为 `tb_scripts=".agents/skills/threadbaton/scripts"`。已绑定 Desktop 的项目请保留原设置，另选终端项目。

```sh
tb_scripts="${CODEX_HOME:-$HOME/.codex}/skills/threadbaton/scripts"
python3 -IB "$tb_scripts/commands.py" mode automatic --surface cli
python3 -IB "$tb_scripts/cli_relay.py" preview plan.json
```

核对目录、计划和文件名后，用预览里的 `confirm` 值替换 `CODE` 再执行。每一步会调用一次模型，请保持终端打开。

```sh
python3 -IB "$tb_scripts/cli_relay.py" run plan.json --confirm CODE
```

### 范围和停止

每个任务最多 12 步，每步最多 8 个新文本文件，父目录须存在。不允许隐藏路径、链接、被忽略的文件或覆盖已有内容。每步返回的完整提案最多 48000 字节。只使用可信的小型 Git 项目，核对范围为索引、已跟踪文件和未忽略的新文件。项目内其他人在此期间改动这些文件会导致停止。

终端会给每一步准备空的临时 Git 目录。协调者只把本次要求、当前步骤、已生效修订和前序新增文件及摘要交给模型。用步骤中的 `change` 预先指定从哪步开始采用新要求。若运行中临时改目标，先停下并核对现场，再为剩余工作准备一份新计划。不得把计划或新文件当作秘密存储。

在同一项目根目录设置上面的 `tb_scripts`，执行 `python3 -IB "$tb_scripts/cli_relay.py" status`。下面各操作用同一脚本，把 ID 换成当前 `checkpoint`。

| 参数 | 效果 |
| --- | --- |
| `pause --checkpoint ID` | 暂停后续执行。已提交的请求可能仍会返回，未发出的新请求被拦截 |
| `resume --checkpoint ID` | 仅在已暂停或已失联的已知安全点重查原计划、前序成果和项目现场。未知回执不重发 |
| `stop --checkpoint ID` | 撤销后续授权。已经写入的文件保留，不能自动恢复 |
| `close --checkpoint ID --reconciled` | 只用于已停但未结清的任务。须先人工确认进程结束、测试结果和项目改动，命令只结清登记 |

选择 `check` 为 `syntax` 时只验证文件清单、文本、Python 或 JSON 语法等，不执行提案。仅在信任生成代码并明确允许执行时选择 `unittest`，启动和恢复时另加 `--allow-tests`。每步会在临时副本运行累计新增代码和测试，操作系统权限与启动者一致。所有检查点都在本机临时目录，系统清理后无法恢复。结果不明或只落盘一部分时先检查现场，切勿自动重跑。

### Desktop 前台协调（实验）

Desktop 前台协调实验只使用项目级安装，程序从项目内查找协调脚本。正式包未通过 Desktop 原生协调验收。前台失联后不要沿用旧请求，先核对聊天、文件和在途操作。没有明确回执时，停止并人工核实，不要重发。

Desktop 实验入口从原聊天使用 `$threadbaton 协调接棒`，必须明确授权新建、投递和归档的数量、任务、允许的文件、检查及换棒条件。可通过“协调状态”“暂停接棒”“恢复接棒”“停止接棒”控制。初始身份核对后工作轮不能执行命令。工作简报含前序内容共限 32000 字节。宿主单项回读最多 20000 个字符，遇到截断会停止。可以另选累计压缩轮次作为里程碑的附加条件。观察中断、实际设置不符或缺少创建审批时不继续。设置中的命令审批权限不能保证聊天工具一定能获得审批。详见[本次阻塞](evidence/rc-0.5.0-desktop.md)。

## Skill 聊天口令

在 Codex 聊天框输入以下口令。模式保存在项目根目录的 `.threadbaton.json`，只影响这个项目。首次设置会绑定当前界面。升级时按[对应安装方式](../README.md#升级和卸载)处理，保留项目配置。

| 口令 | 用途 |
| --- | --- |
| `$threadbaton help` | 查看帮助与示例 |
| `$threadbaton check` | 自检 |
| `$threadbaton prepare` | 准备手动交接 |
| `$threadbaton review` | 只读接手，核对后等授权 |
| `$threadbaton policy` | 查看策略 |
| `$threadbaton policy set --limit 3` | 仅修改压缩轮次 |
| `$threadbaton policy set --threshold 80` | 仅修改预警百分比 |
| `$threadbaton policy reset` | 重置为 2 次和 75%，保留历史 |
| `$threadbaton status` | 查看配置模式、实际模式和降级原因 |
| `$threadbaton mode manual` | 切换手动 |
| `$threadbaton mode assisted` | 切换辅助 |
| `$threadbaton mode automatic` | 切换自动 |
| `$threadbaton handoff` | 按实际模式发起一次交接 |

安装包自带配置工具，查看和保存模式或策略需要 Python 3.9 或更高版本，无需下载源码。仍可使用中文「查看模式」「设置模式 assisted」「交接」。设置模式不会立即交接。宿主能力未确认时，自动偏好保留，实际按手动处理。中文「自动接棒」仍用于发起一次原生自动交接。

**什么时候提醒**　默认在同一主会话确认完成两次压缩后备稿，丢弃旧读数。新窗口用量达到 75% 或预计下一步会达到时提醒。Skill 不常驻，缺少可靠读数就显示未知。

两项可单改或合写，例如 `$threadbaton 设置策略 --压缩轮次 3 --上下文阈值 80`。轮次是正整数，百分比大于 0 且不超过 100，可带小数。策略按本机用户和项目实际路径保存。移动项目后需重新设置，卸载保留原路径的策略。

**只改下一次手动交接**　发送 `$threadbaton handoff manual --effort high --run-mode read-only`。换模型可加 `--model MODEL`，将 MODEL 换成可用的模型 ID。也可以说 `$threadbaton 准备交接 --思考强度 high`。未指定项沿用原值，项目默认模式不变。运行模式可选 default、read-only、workspace-write、full-access、auto-approve。

交接前会展示当前设置和本次预期。接手时自动从本机当前 Desktop 会话记录核对模型、思考强度、工作区权限和审批策略。出现差异或无法核实时先停下。权限需在 Codex 中手动设置，调整后重新核对。

自己开聊天时在 Codex 选择这些设置。明确要求 Desktop 代开时可传递模型和思考强度。完全访问、自动批准等权限仍由你在 Codex 中设置和确认。手动交接始终等你明确授权。

## 当前推荐

优先用 `$threadbaton 准备交接`，在同项目、同界面的空白聊天粘贴完整记录。新会话核对完毕后，仍要等你确认旧端和后台写入已经停止或隔离，再明确授权继续。项目、版本、实际权限或在途结果不清楚时先查证。

手动、辅助和自动三个设置只决定核对通过后如何继续。手动等待授权，辅助请求确认，自动只在能力已核实且授权仍有效时继续约定的下一步。原生新建聊天还需要宿主支持和本次授权。无法确认创建结果时保留记录，人工核对，不重复创建。ThreadBaton 无法强制旧会话停写。

## 项目级选择

### 源码仓库中的开发者工具

以下工具用于完整源码仓库的适配器诊断和配置。在源码根目录执行，命令会保存选择并立即检查实际能否启用。

```sh
# 查看当前配置和实际生效模式
python3 -B scripts/threadbaton_mode.py status --root .

# 与本机安装包共用同一项目的策略
python3 -B -m threadbaton policy --project .
python3 -B -m threadbaton policy reset --project .

# 单独查看旧状态库的压缩轮次和上下文阈值
python3 -B -m threadbaton policy --db ~/.local/state/threadbaton/monitor.sqlite3

# 修改状态库策略，不会清除已有交接历史
python3 -B -m threadbaton policy set \
  --db ~/.local/state/threadbaton/monitor.sqlite3 \
  --limit 3 --threshold 80

# 切换到手动交接
python3 -B scripts/threadbaton_mode.py set --root . --mode manual

# 切换到需要确认的辅助交接
python3 -B scripts/threadbaton_mode.py set --root . --mode assisted

# 请求 Codex Desktop 自动模式
python3 -B scripts/threadbaton_mode.py set \
  --root . --agent codex --surface desktop \
  --mode automatic --desktop-bridge app-server
```

如果自动模式当前不可用，命令会明确显示类似下面的结果，并返回到手动模式：

```text
configured_mode: automatic
effective_mode: manual
当前 Codex Desktop 没有可用的公开桥接，已自动回退为手动交接。
```

命令行是推荐入口。`.threadbaton.json` 仍然保留，方便脚本、团队模板或高级用户固定项目默认值。

模式脚本默认按 `--root` 读取同一项目的策略。传 `--db` 可单独查询其他库。源码监测工具用 `--project` 选择安装包的项目库，具体见[提醒回放](MONITOR.md)。项目策略与原来的全局默认库分开，旧库不会被自动改写。

在项目根目录放置 `.threadbaton.json`，即可固定 Agent、界面和运行模式。没有这个文件时使用 Codex 桌面端的手动模式。

```json
{
  "agent": "codex",
  "surface": "cli",
  "mode": "manual",
  "allow_cross_surface": false,
  "desktop_bridge": "none"
}
```

可选模式为 `manual`、`assisted` 和 `automatic`。当前 MVP 只接受 Codex 桌面端或 Codex CLI。两个界面的自动能力独立检查，配置为不支持的组合时，系统保留配置内容并把有效模式降为手动，同时报告原因。

Codex 桌面端自动模式不应要求用户填写 `desktop_bridge`。ThreadBaton 先准备交接提示，由当前 Codex 调用原生的新会话能力。无法创建新会话、无法传递会话设置或无法确认项目身份时，自动模式回退手动。旧版 `desktop_bridge` 字段只作为兼容字段保留。

```json
{
  "agent": "codex",
  "surface": "desktop",
  "mode": "automatic",
  "allow_cross_surface": false,
  "desktop_bridge": "app-server"
}
```

查看和运行桌面端 MVP：

```sh
python3 -B scripts/codex_desktop_mvp.py status --root .
python3 -B scripts/codex_desktop_mvp.py automatic --root .
```

自动入口先运行隔离的原生 fresh-session 验收，确认 `thread/start` 返回无历史独立线程、模型和目录一致、首轮思考强度生效、ThreadBaton 设置精确回报、只读拒写以及核对后写入后才算通过。它不会修改用户工作树。当前验收不代表已附着或中断一个已经运行的私有 Desktop 会话。

如果用户已经确认一个明确的 Codex 线程 UUID，可以使用辅助 queue 入口投递一条消息：

```sh
python3 -B scripts/codex_desktop_queue.py \
  --thread <THREAD_UUID> \
  --message "请继续处理下一项"
```

这个入口默认只排队，不自动恢复线程，也不宣称已经附着桌面会话或取得写入权。`--resume` 必须由用户明确选择。

## Codex CLI MVP 入口

在项目根目录查看当前配置和有效模式：

```sh
python3 -B scripts/codex_mvp.py status --root .
```

配置为 `codex`、`cli`、`automatic` 且本机 Codex CLI 版本通过检查后，可以运行：

```sh
python3 -B scripts/codex_mvp.py automatic --root . --natural
```

当前入口运行已验证的隔离演练，不会打开用户项目或修改用户工作树。它用于确认自动路径和宿主能力，真实项目入口会在这条同界面链路继续验收后再开放。

## 全自动模式的启用条件

以后若要实现全自动，至少要同时满足以下条件。

1. 能可靠识别当前主会话和压缩完成事件。
2. 能读取同一轮成功结束后的新占用读数。
3. 能停止旧会话及其正在运行的写入任务。
4. 能创建没有错误旧历史、且直接绑定原项目的新聊天。
5. 新聊天的项目 ID、绝对工作区路径和 Git 根目录与原会话一致。
6. 能先让新聊天只读核对。
7. 能把一次性写入许可绑定到任务、指令版本、快照和目标会话。
8. 会话或写入回执不明确时标记 `uncertain`，停止重试。
9. 新会话核实模型、思考强度、持续模式和目标模式。手动交接以用户本次指定项为准，其余继承。
10. 用户可以随时暂停、取消、修改目标或恢复手动模式。

任何一项能力缺失，都只能使用手动模式或辅助模式。Codex CLI 和 Codex 桌面端都必须分别完成隔离验收，不能互相继承自动能力。
