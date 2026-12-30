# 0.5.1 在线安装验收

2026-12-30 · TB-130 · macOS · [桌面端与终端安装口令](../../README.md#在线安装)

## 选择与限制

桌面端和 Codex CLI 共用 [Codex 自带的技能安装器](https://developers.openai.com/codex/skills/)。两端使用同一个 Codex 主目录时只需安装一次。本次测试的安装器默认写入 `$CODEX_HOME/skills/threadbaton`，未指定时使用 `~/.codex/skills/threadbaton`。普通终端可直接运行同一安装器的 Python 脚本。没有引入新包管理器、远程安装脚本或常驻进程。

旧标签的源码子目录只有 4 个文件。安装器能复制它们，但自检会提示缺少 store.py。在线安装请使用主分支的完整目录。原 v0.5.1 的项目级 ZIP 已经包含全部依赖。两个渠道的 12 个技能文件相同。无需改动已发布的标签、ZIP 和交接策略。

## 隔离验收

| 检查 | 结果 |
| --- | --- |
| 源码与安装包 | ZIP 的 SHA-256 为 `95bbe3a33ec9b81bbdf44b03ce915ef716d3218c4350605e1b83e25356de8dcc`。在线目录与 ZIP 中的技能文件清单、内容全部一致。缺失、多余和内容不一致均能检出 |
| 官方安装器 | 在临时 HOME 中分别启动桌面端随附运行时 0.180.0-alpha.5.1 和独立 CLI 0.180.0。安装前核实只有系统安装器。以本地目录生成下载样本，在安装器的下载边界提供该样本。默认路径及含空格的自定义 CODEX_HOME 均通过。重复安装被拒绝，原文件保持不变 |
| 交叉识别 | 每次安装后分别调用两个运行时的 skills/list。两端均识别到唯一启用的用户级 ThreadBaton，没有加载错误。两种界面分别自检、准备交接和核对工作树。没有真实聊天设置时总核对保留等待。项目内未新增文件 |
| 回归 | Python 3.9.6 完整回归 229 项通过。独立 Python 3.14.9 本次新增的 2 项安装测试通过。前台协调的既有限制见 [TB-129](../ISSUES.md)。原 ZIP 的重建、升级和卸载通过 |

本次核对安装器和技能发现接口，没有启动模型或新建日常聊天。此前的[两条真实聊天验收](worktree-0.5.1.md#两个真实-desktop-聊天)使用项目 ZIP。Desktop 前台协调实验仍需项目安装。个人技能发现不意味着允许跨界面交接。

## 维护复核

`threadbaton/` 下的 Python 模块是源文件。官方安装器只复制指定技能目录，不能依赖仓库其他目录。运行 `python3 -B scripts/sync_skill.py --write` 从打包清单刷新技能目录中派生的 8 个脚本。检查差异后将这些文件和对应源码一起提交。避免单独修改副本。

```sh
python3 -B scripts/sync_skill.py
python3 -B -m unittest discover -s tests -p 'test_online_install.py'
python3 -B scripts/check_release.py
```
