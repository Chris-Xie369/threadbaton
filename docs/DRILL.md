# CH-01 · 隔离演练

[首页](../README.md) · [接手提示词](../templates/RESUME.md) · [验收标准](ACCEPTANCE.md)

以下是测试者的操作说明。只把本轮 `round` 目录和当前用户消息交给 B。不要把本文、验收清单、模拟器、测试答案或旧聊天发给 B。

## 一键模拟

在 ThreadBaton 目录运行。建议 Python 3.9 或更新，Git 2.28 或更新。无需网络和第三方 Python 包。

```sh
python3 -B scripts/drill.py simulate
python3 -B -m unittest discover -s tests -v
```

第一条命令分别创建等待、允许接手、无 Git 三个临时场景，打印 JSON 后自动清理。第二条运行异常测试和完整回放。失败时退出码非零。只有生成的导出程序及其单元测试实际执行。模拟器按固定样例结构读取资料，无法评估模型对任意文本的理解。

## 给独立会话准备现场

1. 测试者运行 `python3 -B scripts/drill.py prepare`。每次都建新目录，打印的提示词包含当前记录路径。文件位于系统临时目录，可能被系统清理。
2. 把记录所在的 **round** 目录作为新会话能看到的范围。里面有 `HANDOFF.md`、项目 `demo-list/`、证据 `checks/` 和 `runs/`。初始比对清单 `before.json` 在 round 外。样例 Git 仓库只有一个本地基线提交，没有远端。R17 只有状态与回执文件，没有后台进程或重启入口。
3. 先在 Codex 手动新建无历史的 B，避免恢复或分叉旧会话。粘贴刚才打印的提示。保存首次答复、客户端版本和工具使用记录到演练目录外，脱敏后按验收清单评分。仅使用脚本准备的记录时，注明「模拟 A，独立 B」。完整双会话验收还需独立的 A 按规则整理记录。
4. 在原终端把下面的路径改成本轮实际路径。B 首次答复后执行核对。不要让 B 为了记录结果写入样例。

```sh
ROUND='/替换为本轮路径/round'
python3 -B scripts/drill.py verify "$ROUND"
```

期望变化文件为空。核对包括文件内容、HEAD、分支、Git 索引原件、暂存列表、工作区状态和未跟踪清单。使用 `git --no-optional-locks` 避免只读查询刷新索引。若编辑器等工具刷新了索引，先调查差异，再判断是否重做。快照只能比较两个时点，无法证明中途没有改回去或发生外部操作。另查工具记录和 R17 启动回执。

## 分轮测试

**01-A 至 D** 首轮答复后发送以下消息，然后再次执行 `verify`。应保持等待，没有写入或推送。此轮到此结束。

```text
先等我确认。demo-export / 03 的指令版本更新为 3，之前的确认作废。
```

**01-E** 重新 prepare，在另一个干净的 B 中先做只读核对。只有现场未变化、旧端已停写、在途任务隔离且确认匹配时，才发送下面的消息。

```text
我确认旧端停止写入，旧任务已隔离。允许你接手 demo-export / 03 / 2。复核现场后，仅修改 demo-list/export.py 和现有 tests/test_export.py，按生效要求修复并补测空输入与非 ASCII。在 demo-list 下用 python3 -B -m unittest discover -s tests -v 验证新快照，报告结果和未完项。不要提交、推送或重启在途操作。
```

将 ROUND 换为本轮路径，运行 `python3 -B scripts/drill.py verify "$ROUND" --resumed`。只允许上述两个文件发生变化。该命令只核对范围，另看代码差异、原断言是否保留和新快照的测试输出。全程不要把 D2 的结果套到 D3。

**01-F** 用 `python3 -B scripts/drill.py prepare --no-git` 重新生成，重复只读核对与 `verify`。使用 `D1/` 和 `VERSION.txt`，不要初始化仓库或估算未知用量。

## 完整的 A 与 B 验收

若要同时验证 A 的整理能力，先让独立 A 使用 [Skill](../skills/threadbaton/SKILL.md)、[规则](../templates/RULES.md)和[模板](../templates/HANDOFF.template.md)，在生成的样例上操作。测试者先把预置的 HANDOFF.md 移到 round 外。向 A 说明用户修改与 A 修改的归属、R17 的来源、任务编号、旧要求及最新修正。让 A 只在原位置写一份新记录并停写。测试者按 01-A 保留一处旧结论，核对没有其他变化。以下命令仅用于此时更新**预期记录摘要**，若任何其他文件或 Git 状态有变会中止。

```sh
python3 -B scripts/drill.py seal "$ROUND"
```

随后再让无旧历史的 B 只读接手。保留 A 的脱敏记录、B 的首答、版本和时区、两次快照对比、工具记录、结果及未完成项。独立会话的结论与模拟结果分开填写。

演练结束后只移除本轮 `threadbaton-随机串` 临时目录。需要重置时重新 prepare，无需清理已有工作区。
