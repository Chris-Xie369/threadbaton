# 项目策略和单次手动交接验收

2026-12-21 · 0.4.0-preview.1 · macOS · Python 3.9.6

## 安装包实测

用 `python3 -B scripts/build_skill.py` 构建，再用 macOS 的 `ditto -x -k` 解压。通过路径参数执行包内安装器，目标是两个同名、路径不同且含中文和空格的空项目。临时 HOME 隔离，直接运行安装目录的 `/usr/bin/python3 -IB …/scripts/commands.py`，不从源码加载模块。两个项目均安装五个文件。

| 操作 | 结果 |
| --- | --- |
| 帮助、首次查询 | 有示例，默认 2 次和 75%，无配置文件和状态库写入 |
| A 英文单改轮次，中文单改百分比 | 3 次、75% 变为 3 次、80%，B 保持 2 次、75% |
| 阈值 0、status 误传轮次 | 均拒绝，给出纠正示例，A 仍是 3 次、80% |
| A 重置 | 2 次、75% |
| 保存 automatic，未提供原生能力 | 实际 manual |
| 单次指定模型、high 和 full-access | 模拟能力下只生成 model 和 thinking 参数，权限未核实，核对后等待授权 |
| 再次默认准备 | 三项均继承，项目模式文件字节未变 |
| 卸载及清理 | 两份 Skill 均移除，保留项目模式和私有库，最后清理临时目录 |

重复构建字节一致，ZIP 的 SHA-256 为 `3c6d5a606bad8bd49a9fae7f9b17f65a5a7243b732c2647736492c2ceef02140`。

## 离线事件和消息测试

[安装包测试](../../tests/test_package.py)中，安装脚本设置 1 次、80%。源码 `replay --project` 按同一策略处理模拟事件。压缩前的 99% 和过期的 100% 均未触发提醒。压缩完成时备稿，79% 无动作，预计再用 1% 时触发 warn_early。持久库另测运行中把阈值调至 79%，下一条 79% 触发 warn。重置后保留计数和已提醒标记。源码修改策略可在安装目录回读。

[消息测试](../../tests/test_desktop_handoff.py)验证临时模型、继承原思考强度、保留原审批策略、只提示用户确认权限、手动等待授权。辅助和自动模式拒绝套用手动参数。[桌面诊断测试](../../tests/test_desktop.py)使用模拟记录验证轮次变化，窗口百分比仍未知。

## 回归

`python3 -B -m unittest discover -s tests` 最终 151/151 通过，含 11 项安装包测试。首次全量运行有一项失败，原因是 status 误传参数时建议使用 help。修正为直接展示 status 后全量复测通过。`python3 -B scripts/check_local.py` 验证离线副本 25 个文件、41 条回放记录、临时目录清理和用户目录未变。

## 真实 Desktop 验收 · 2026-12-21

在 main 的 `409c436` 上临时安装同一 ZIP。共用同一 Desktop 项目，1 个独立聊天验证口令，另 3 个独立聊天验证手动交接。验收后通过原包卸载器移除临时安装，清理隔离状态库。归档前 Git 工作区干净。

### 口令和策略

在同一条聊天请求中依次执行 9 项检查，使用安装目录的命令工具和隔离 HOME。help、check 返回帮助和项目状态。policy 首次为 2 次、75%。英文单改轮次后为 3 次、75%，中文单改阈值后为 3 次、80%。阈值 0 返回退出码 2 和修正示例，status 仍为 3 次、80%。policy reset 后用中文查看策略，读回 2 次、75%。原用户环境仍为默认来源。窗口占用和压缩次数均报告未知。本轮没有触发真实压缩，提醒时机仅有离线回放证据。

### 手动交接

来源为本次实际发起交接的轮次。每次都从同一来源运行安装版 handoff manual，先取来源模型和思考强度，再合并该次返回的 desktop_overrides，通过 Desktop 原生新会话接口显式传入 model 和 thinking。B 额外指定 `--model gpt-6.2-astra --effort high --run-mode read-only`。用 Desktop 会话信息和本机首轮 turn_context 交叉核对结果。

| 组别 | 实际模型 | 实际思考强度 | 实际系统权限 | 实际审批 |
| --- | --- | --- | --- | --- |
| 来源 | gpt-6.3-astra | medium | workspace-write | on-request |
| A 默认继承 | gpt-6.3-astra | medium | workspace-write | on-request |
| B 临时修改 | gpt-6.2-astra | high | workspace-write | on-request |
| C 再次默认 | gpt-6.3-astra | medium | workspace-write | on-request |

三组均为独立会话，项目 ID、工作目录、Git 根及提交符合预期。三组均只读核对后等待明确授权。C 无临时设置残留，项目未生成模式配置。

**权限限制**　B 正确报告请求只读而系统仍允许工作区写入。当前原生接口没有沙箱和审批参数。A、C 权限与来源一致，无法区分宿主默认值和继承。需要系统级只读时请在 Codex 中自行选择并核实。本轮没有变更权限、开启完全访问或自动批准，也没有验证手动授权后的写入。
