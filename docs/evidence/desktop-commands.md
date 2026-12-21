# Codex Desktop 英文口令实测

2026-12-21 · macOS · 0.3.1-preview.2 · 项目级 Skill

在无既有安装和项目配置的 ThreadBaton 仓库中，从预览包安装 Skill。在同一个新聊天逐条发送以下口令，每条完成后再继续。

| 顺序 | 口令 | 实际结果 |
| --- | --- | --- |
| 1 | `$threadbaton help` | 列出六条口令和三种模式的区别 |
| 2 | `$threadbaton status` | 正确报告默认手动模式及 Desktop 界面 |
| 3 | `$threadbaton mode assisted` | 配置文件读回 assisted |
| 4 | `$threadbaton mode automatic` | 配置文件读回 automatic，此时尚未交接 |
| 5 | `$threadbaton handoff` | 附加只读任务范围，创建同项目独立聊天。接手方无需追加确认，直接报告 0.3.1-preview.2 和 automatic |
| 6 | `$threadbaton mode manual` | 原测试聊天切回手动，配置文件读回 manual |

六项通过。单独核对了接手聊天的最终回复。用随包卸载器移除本次安装，核实临时配置后清理。未将聊天记录或项目标识纳入仓库。

本次只验证 Desktop 英文口令与只读接棒。终端聊天和中文口令未在本轮实测。无源码项目安装见 [安装包测试](../../tests/test_package.py)。
