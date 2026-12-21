# ThreadBaton 模式说明

ThreadBaton 把“整理交接”和“自动切换”分开。安装 Skill 不会启动后台服务。

| 模式 | 当前可用范围 | 触发方式 | 是否创建新聊天 | 适合场景 |
| --- | --- | --- | --- | --- |
| 手动交接 | Codex 桌面端、Codex CLI | 发送 `$threadbaton 准备交接` | 否 | 第一次使用和所有平台的安全默认值 |
| 辅助交接 | Codex 桌面端、Codex CLI | 用户启用后记录状态并请求确认 | 用户确认 | 用户已经熟悉流程，仍希望保留确认 |
| 原生协作式接棒 | Codex CLI → Codex CLI、Codex 桌面端 → Codex 桌面端 | 当前会话按提示写交接并调用原生新会话 | 是 | ThreadBaton 负责提示和核对，不管理 Desktop 私有线程 |
| Claude Code 自动接棒 | Claude Code → Claude Code | 选择 `automatic` 且完成宿主演练 | 是 | Codex MVP 后的第二个平台 |
| 跨界面或跨 Agent | 未启用 | 无 | 否 | 后续适配器阶段 |

## Skill 聊天口令

在 Codex 聊天框输入以下口令。模式保存在项目根目录的 `.threadbaton.json`，只影响这个项目。首次设置会绑定当前界面。升级时先用旧包卸载，再安装新版，配置会保留。

| 口令 | 用途 |
| --- | --- |
| `$threadbaton help` | 查看帮助 |
| `$threadbaton status` | 查看配置模式、实际模式和降级原因 |
| `$threadbaton mode manual` | 切换手动 |
| `$threadbaton mode assisted` | 切换辅助 |
| `$threadbaton mode automatic` | 切换自动 |
| `$threadbaton handoff` | 按实际模式发起一次交接 |

安装包自带配置工具，查看和保存模式需要 Python 3.9 或更高版本，无需下载源码。仍可使用中文「查看模式」「设置模式 assisted」「交接」。设置模式不会立即交接。宿主能力未确认时，自动偏好保留，实际按手动处理。中文「自动接棒」仍用于发起一次原生自动交接。

## 当前推荐

在 Codex Desktop 中可以直接说 `$threadbaton 自动接棒`。当前 Codex 先写好交接内容，再使用原生的新会话能力，在同一项目创建没有原聊天历史的独立会话。新会话先只读核对项目身份、交接上下文和会话设置。手动模式等待授权，辅助模式请求确认，自动模式核对通过后直接继续。创建失败、项目绑定不一致、核对失败或设置无法确认时，保留交接记录并回退手动模式。ThreadBaton 不强制停止旧会话，也不调用 Desktop 私有 interrupt。

在真实项目中先使用手动交接。准备换聊天时发送 `$threadbaton 准备交接`，新聊天先只读核对，用户确认后再继续开发。连续几次确认流程稳定后，可以在同一个 Agent、同一种界面内切换到辅助模式或自动模式。

桌面端诊断发现记录不完整、来源冲突或最后记录过旧时，返回手动模式。百分比未知时不猜测，也不自动创建新聊天。

## 项目级选择

### 源码仓库中的开发者工具

以下工具用于完整源码仓库的适配器诊断和配置。在源码根目录执行，命令会保存选择并立即检查实际能否启用。

```sh
# 查看当前配置和实际生效模式
python3 -B scripts/threadbaton_mode.py status --root .

# 查看状态库实际保存的压缩轮次和上下文阈值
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

模式状态会显示 ThreadBaton 默认策略，包括压缩轮次上限 2 次和上下文窗口预警阈值 75%。`threadbaton policy` 查看的是指定 SQLite 状态库实际保存的策略，也可以用 `policy set` 修改。如果初始化状态库或修改策略时使用了 `--limit` 或 `--threshold`，以该状态库的结果为准。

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
9. 新会话实际继承原会话的模型、思考强度、持续模式和目标模式。
10. 用户可以随时暂停、取消、修改目标或恢复手动模式。

任何一项能力缺失，都只能使用手动模式或辅助模式。Codex CLI 和 Codex 桌面端都必须分别完成隔离验收，不能互相继承自动能力。
