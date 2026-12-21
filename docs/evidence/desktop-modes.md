# Codex Desktop 三模式实测 · Live handoff trials

2026-12-21 (UTC+8) · 0.3.0-preview.10 · 本地测试快照 / Local snapshot `802d91e9ce8d`

同一真实项目中依次创建三个独立的 Desktop 会话。每次首条消息指定一种模式、预期项目 ID、工作目录、Git 根目录、提交和一个临时文件任务。新会话先只读核对。测试发起会话模拟手动授权和辅助确认，自动组没有后续消息。

Three fresh sessions ran sequentially in one real project. Each initial message specified a mode, the expected project ID, working directory, Git root, commit, and a temporary file task. The source session supplied the authorization and confirmation for the first two trials. Automatic mode received no follow-up.

| Mode | 首轮行为 / First response | 后续消息 / Follow-up | 读回 / Readback | 结果 / Result |
| --- | --- | --- | --- | --- |
| manual | 只读后停下 / Waited | 明确授权 / Authorization | `MANUAL_MODE_PROBE` | 通过 / Pass |
| assisted | 提示等待确认 / Requested confirmation | 确认 / Confirmation | `ASSISTED_MODE_PROBE` | 通过 / Pass |
| automatic | 核对后同轮执行 / Continued in the same turn | 无 / None | `AUTOMATIC_MODE_PROBE` | 通过 / Pass |

每组只创建、写入、读回并删除对应的 `work/threadbaton-<mode>-mode-probe.txt`。最终 Git 工作区干净，提交未改变。项目和会话标识、私人路径及原始聊天不公开。

Each trial created, wrote, read, and removed its own file. Git remained clean at the same commit. Project and session identifiers, personal paths, and raw conversations are omitted.

本次验证的是新会话收到明确模式指令后的行为。未通过安装包触发全流程，未测试压缩自动触发或并发写入保护。

These trials exercised recipient behavior with explicit mode instructions. They did not exercise an installed Skill end to end, automatic compaction triggers, or concurrent writer protection.
