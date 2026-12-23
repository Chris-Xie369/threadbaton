# ThreadBaton · 接棒

**中文** · [English](README.en.md) · [下载 macOS 安装包](dist/ThreadBaton-0.5.0-macOS.zip) · [反馈与建议](https://github.com/Chris-Xie369/threadbaton/issues) · [MIT](LICENSE)

ThreadBaton 帮你把没做完的编程任务交给一个全新的 Codex 会话。新会话先检查自己打开的项目，再根据你选择的模式决定何时动手。

例如，你刚修好导出功能，单元测试已通过，集成测试还在跑。交接时可以写清楚「保留当前改动，先查已有测试结果，失败时只修导出模块」。新会话能据此接着做，避免重复启动测试，也知道哪些文件不能动。

## 第一次使用

当前正式版为 **0.5.0**。推荐先在 macOS 的 Codex Desktop 中做一次手动交接。

1. 下载并解压[项目级 Skill](dist/ThreadBaton-0.5.0-macOS.zip)，双击「安装.command」，选择目标项目根目录。安装器只在该项目的 `.agents/skills/threadbaton/` 下放置十一个文件。无需 Python 或管理员权限。
2. 在 Codex 打开同一项目，发送 `$threadbaton 自检`。检查回复中的项目名、界面和实际模式。首次加载失败时，在该项目新开聊天再试。
3. 在原会话发送 `$threadbaton 准备交接`。检查生成的记录，移除凭据和无关信息。
4. 在同一项目的相同工作目录新开空白聊天，粘贴完整区块，包括第一行 `$threadbaton 只读接手`。
5. 核对新会话的回复。确认旧会话已停写、后台任务受控后，可以说「允许接手，只执行刚核对的下一步并验证」。

若 macOS 阻止脚本，可按[安装说明](packaging/macos/先读我.txt)手动复制 Skill。卸载时双击「卸载.command」并选择原项目。卸载器会保留你修改过的文件。

## 0.5.0 新功能 · 终端分步接棒

把任务拆成几步，先核对每一步允许新建的文件，再一次启动。比如 A 写计费规则，B 做汇总，C 做命令行。每棒都会收到最新要求和前面几棒的成果。协调程序等上一棒退出，核对项目、检查结果并写入新文件，才会启动下一棒。已有文件不会被覆盖。

在有初始提交的独立 Git 项目安装 Skill，准备 Python 3.9+ 和已登录的 Codex CLI。先把下方内容保存为新的 `plan.json`。这个例子只检查语法，不执行生成的代码。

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

在这个项目的终端里执行下面两行。已绑定 Desktop 的项目请保留原设置，另选终端项目。

```sh
python3 -IB .agents/skills/threadbaton/scripts/commands.py mode automatic --surface cli
python3 -IB .agents/skills/threadbaton/scripts/cli_relay.py preview plan.json
```

核对目录、计划和文件名后，用预览里的 `confirm` 值替换 `CODE` 再执行。每一步会调用一次模型，请保持终端打开。

```sh
python3 -IB .agents/skills/threadbaton/scripts/cli_relay.py run plan.json --confirm CODE
```

[暂停、恢复和停止](docs/MODES.md#前台分步接棒) · [三个真实终端样例](docs/evidence/cli-07/README.md) · [正式包验收](docs/evidence/release-0.5.0.md)

**Desktop 协调仍为实验功能。** 本次[原生聊天创建受阻](docs/evidence/rc-0.5.0-desktop.md)。不能审批时保留手动交接。不会自动切到终端，也不会按窗口百分比在后台接管已有会话。

## 三种交接模式

| 模式 | 新会话只读核对通过后 | 适合什么时候用 |
| --- | --- | --- |
| 手动 `manual`（默认） | 报告核对结果，等你明确授权 | 第一次使用，或想先检查现场 |
| 辅助 `assisted` | 主动询问你是否继续，确认后执行 | 希望每次交接都有确认提醒 |
| 自动 `automatic` | 直接继续已授权的下一步 | 任务范围明确，旧端已停写 |

在 Codex 聊天框输入以下口令。模式保存在项目根目录的 `.threadbaton.json`，只影响这个项目。首次设置会绑定当前界面。升级时先用旧包卸载，再安装新版，配置会保留。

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

安装包自带配置工具，查看和保存模式或策略需要 Python 3.9 或更高版本，无需下载源码。仍可使用中文「查看模式」「设置模式 assisted」「交接」。设置模式不会立即交接。宿主能力未确认时，自动偏好保留，实际按手动处理。中文「自动接棒」仍用于发起一次原生自动交接。 [详细说明](docs/MODES.md)

**什么时候提醒**　默认在同一主会话确认完成两次压缩后备稿，丢弃旧读数。新窗口用量达到 75% 或预计下一步会达到时提醒。Skill 不常驻，缺少可靠读数就显示未知。

两项可单改或合写，例如 `$threadbaton 设置策略 --压缩轮次 3 --上下文阈值 80`。轮次是正整数，百分比大于 0 且不超过 100，可带小数。策略按本机用户和项目实际路径保存。移动项目后需重新设置，卸载保留原路径的策略。

**只改下一次手动交接**　发送 `$threadbaton handoff manual --effort high --run-mode read-only`。换模型可加 `--model MODEL`，将 MODEL 换成可用的模型 ID。也可以说 `$threadbaton 准备交接 --思考强度 high`。未指定项沿用原值，项目默认模式不变。运行模式可选 default、read-only、workspace-write、full-access、auto-approve。

交接前会展示当前设置和本次预期。接手时自动从本机当前 Desktop 会话记录核对模型、思考强度、工作区权限和审批策略。出现差异或无法核实时先停下。权限需在 Codex 中手动设置，调整后重新核对。

自己开聊天时在 Codex 选择这些设置。明确要求 Desktop 代开时可传递模型和思考强度。完全访问、自动批准等权限仍由你在 Codex 中设置和确认。手动交接始终等你明确授权。

## 会传递什么

- 任务目标、最新修正、权限边界、待确认事项，以及明确的暂停要求。
- 项目身份、分支、提交、未提交改动及归属，已通过、失败或尚未运行的检查。
- 在途任务、查询结果的方法、下一步和验收条件。原生交接还会核对模型、思考强度、持续模式和目标模式。

原生交接使用同一项目的新会话，不复制旧聊天历史。项目 ID、绝对工作目录、Git 根目录或设置无法核实时，停止自动执行并保留手动交接入口。遇到不确定的写入结果，先查现场，避免重复执行。

## 能力与限制

- [Desktop 三模式实测](docs/evidence/desktop-modes.md)覆盖临时文件的写入、读回和清理。[Codex CLI 验证](docs/evidence/CH-04.md)在隔离环境完成。暂不自动跨界面或跨助手接棒。
- Skill 不常驻，不强制锁文件或关闭旧聊天。安装后不会自行监控上下文或定时开聊天。协调者只在本次批准的任务里工作。临时工作进程接收本次要求与前序新增文件，不要在其中包含凭据。
- 助手仍使用宿主的模型服务。把真实记录保存在仓库外，避免在公开 Issue 中粘贴聊天、密钥、私人路径或会话编号。

## 开发与验证

安装 Git 和 Python 3 后，在源码根目录运行。离线演练只使用虚构项目，无需登录 Codex。

```sh
git clone https://github.com/Chris-Xie369/threadbaton.git
cd threadbaton
python3 -B scripts/drill.py simulate
python3 -B -m unittest discover -s tests
```

[离线试用](docs/LOCAL.md) · [交接模板](templates/HANDOFF.template.md) · [完整示例](examples/HANDOFF.example.md) · [提醒回放](docs/MONITOR.md) · [设计方案](docs/PLAN.md) · [平台支持](docs/PLATFORMS.md) · [验收标准](docs/ACCEPTANCE.md) · [进度](docs/PROGRESS.md) · [变更记录](docs/CHANGELOG.md)

## 反馈与许可

欢迎用中文或英文[提交问题或建议](https://github.com/Chris-Xie369/threadbaton/issues/new)，也欢迎提交代码、文档和测试。请先看[贡献指南](CONTRIBUTING.md)。

项目采用 [MIT 许可证](LICENSE)。使用、修改和再分发时请保留版权及许可声明。
