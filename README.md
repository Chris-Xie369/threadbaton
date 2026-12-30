# ThreadBaton · 接棒

**中文** · [English](README.en.md) · [下载 macOS 正式版 0.5.1](https://github.com/Chris-Xie369/threadbaton/releases/download/v0.5.1/ThreadBaton-0.5.1-macOS.zip) · [反馈](https://github.com/Chris-Xie369/threadbaton/issues) · [MIT](LICENSE)

**换个聊天，接着做。** ThreadBaton 把最新要求、已完成的工作、要保留的改动和下一步整理成一段可以复制的文字。

比如导出功能已经修好，集成测试还在跑。交接时写清楚“先查已有测试结果，失败时只修导出模块”，新聊天就知道先查哪里、哪些文件不能动。

**0.5.1 已进入维护期。** 以修复日常交接问题为主。遇到遗漏要求、重复执行或项目核对错误，请[提交脱敏示例](CONTRIBUTING.md#中文)。

**0.5.1 新增分支与工作树核对。** 即使提交号相同，换到另一个分支或工作树也会停下。[核对方式](docs/MODES.md#分支与工作树) · [桌面实测](docs/evidence/worktree-0.5.1.md#两个真实-desktop-聊天)

## 第一次使用

日常使用选 **0.5.1**，支持 Codex 桌面端和终端。解压后双击「安装.command」，选择项目根目录。在这个项目发送 `$threadbaton 自检`。安装无需管理员权限，配套命令需要 Python 3.9 或更高版本。

Git 项目请使用支持 `git worktree list --porcelain -z` 的 Git。升级时先用旧包卸载，再装新版。两端都用 0.5.1，回原聊天重新准备交接，保留两行核对数据。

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

<details>
<summary>手动安装、升级和卸载</summary>

若 macOS 阻止脚本，将解压出的 threadbaton 文件夹复制到项目的 `.agents/skills/` 下，不覆盖已有安装。卸载时双击原包「卸载.command」，选择原项目。升级前先用旧包卸载。配置和用户改过的文件会保留。

</details>

[完整交接模板](templates/HANDOFF.template.md) · [虚构示例](examples/HANDOFF.example.md) · [口令与设置](docs/MODES.md#skill-聊天口令) · [离线试用](docs/LOCAL.md) · [验收](docs/ACCEPTANCE.md) · [进度](docs/PROGRESS.md) · [变更](docs/CHANGELOG.md) · [贡献](CONTRIBUTING.md) · [MIT 许可](LICENSE)
