# ThreadBaton · 接棒

**中文** · [English](README.en.md) · [macOS 离线包 0.5.1](https://github.com/Chris-Xie369/threadbaton/releases/download/v0.5.1/ThreadBaton-0.5.1-macOS.zip) · [反馈](https://github.com/Chris-Xie369/threadbaton/issues) · [MIT](LICENSE)

**换个聊天，接着做。** ThreadBaton 把最新要求、已完成的工作、要保留的改动和下一步整理成一段可以复制的文字。

## 在线安装

**在 Codex 桌面端或 Codex CLI 对话框里发送这一行。** 两端共用同一 Codex 主目录时，只需安装一次。

```text
$skill-installer https://github.com/Chris-Xie369/threadbaton/tree/main/skills/threadbaton
```

**直接在 macOS 终端安装**也可以。在启动过 Codex 的账户下执行下面这一行。它使用同一个安装器，不需要调用模型。

```sh
python3 -B "${CODEX_HOME:-$HOME/.codex}/skills/.system/skill-installer/scripts/install-skill-from-github.py" --url https://github.com/Chris-Xie369/threadbaton/tree/main/skills/threadbaton
```

两种方式任选一种。安装完成后，在项目的 Codex 对话里发送 `$threadbaton 自检`。若未识别，重启 Codex。已有同名目录时安装器会停止，请先看[升级和卸载](#升级和卸载)。

适用版本为 0.5.1。配套命令需要 Python 3.9+。Git 项目需要支持 `git worktree list --porcelain -z` 的 Git。在线安装使用 `main` 的完整目录。请勿把地址中的 `main` 换成 `v0.5.1`，该标签的源码子目录缺少依赖。[离线 ZIP](https://github.com/Chris-Xie369/threadbaton/releases/tag/v0.5.1) 包含完整技能。

## 第一次使用

两端都用 0.5.1，回原聊天重新准备交接，保留两行核对数据。即使提交号相同，换到另一个分支或工作树也会停下。[核对方式](docs/MODES.md#分支与工作树) · [桌面实测](docs/evidence/worktree-0.5.1.md#两个真实-desktop-聊天)

1. **在旧聊天准备交接。** 发送 `$threadbaton 准备交接`。检查生成的内容，去掉密钥和无关信息。
2. **在新聊天核对。** 在同一界面、同一项目和目录新开空白聊天，粘贴以 `$threadbaton 只读接手` 开头的完整区块。先看项目、改动、设置和进行中的任务是否对得上。
3. **确认后继续。** 确定旧聊天和后台写入已停止或隔离后，再发“允许接手，只执行刚核对的下一步并验证”。

如果项目或权限对不上、有人还在写文件，或上次操作结果不明，先停下来核实。只读提示不能锁住文件。真实交接记录请放在仓库外的私有位置。

**不想安装？** 复制[通用手动提示](templates/RESUME.md)即可尝试。它只传递文字。Claude Code、OpenCode 等其他助手的原生接棒尚未验收。

## 三种交接模式

| 模式 | 新聊天核对通过后 |
| --- | --- |
| 手动（默认） | 等你明确授权 |
| 辅助 | 主动询问，等你确认 |
| 自动 | 宿主能力和授权均已核实才继续约定的下一步 |

发送 `$threadbaton 帮助` 查看口令，`$threadbaton 查看模式` 查看实际模式。安装不会启动后台服务。日常交接不需要切换模式。

- **终端分步任务**可在独立项目按批准清单新建文件，需要保持终端打开。macOS 系统 Python 3.9.6 已通过完整回归。部分 Python 3.14 环境无法打开协调数据库，详见[兼容性记录](docs/evidence/worktree-0.5.1.md)。见[两步示例](docs/MODES.md#前台分步接棒)。
- **桌面端自动协调**仅限隔离实验。无人值守接管未开放。前台失联或创建结果不明时，先人工核实，不要重复发起。见[适用范围](docs/GOALS.md)。

## 升级和卸载

- **在线个人安装**默认使用 `~/.codex/skills/threadbaton`。自定义了 `CODEX_HOME` 时使用其下的 `skills/threadbaton`。等现有任务结束，请 Codex 核实安装位置，把该技能单独移到技能目录以外备份，保留项目配置。升级时再发一次安装口令。若之前装到了缺少 `store.py` 的版本，也按此处理。
- **仅在一个项目使用**可选离线 ZIP。解压后双击「安装.command」，选择项目根目录。卸载或升级前使用原包「卸载.command」。避免同时保留个人版和项目版。若 macOS 阻止脚本，请看包内「先读我.txt」。
- 两个界面共用安装文件，交接仍须留在原界面。Desktop 前台协调实验需要项目级安装。遇到问题请[提交脱敏示例](CONTRIBUTING.md#中文)。

[完整交接模板](templates/HANDOFF.template.md) · [虚构示例](examples/HANDOFF.example.md) · [口令与设置](docs/MODES.md#skill-聊天口令) · [离线试用](docs/LOCAL.md) · [验收](docs/ACCEPTANCE.md) · [进度](docs/PROGRESS.md) · [变更](docs/CHANGELOG.md) · [贡献](CONTRIBUTING.md) · [MIT 许可](LICENSE)
