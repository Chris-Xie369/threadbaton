# 交接前后设置核对

2026-12-21 · macOS · Codex Desktop · 0.4.0-preview.2 · TB-34

在 main 94fddac 加本轮候选改动上构建 ZIP，SHA-256 为 `e7e2ff02e4514c8cf86b827a45d1667193c7c0240f55a826f47227c3f585a2a5`。原包解压后临时安装在当前项目。来源聊天运行安装版 handoff manual，展示两组预期及需手动处理的权限。两次均从同一来源创建同项目独立聊天，显式传递模型和思考强度。接手消息携带 expected_settings 和手动只读要求，没有提供实际值。

| 设置 | 来源及默认预期 | 默认实际 | 临时预期 | 临时实际 |
| --- | --- | --- | --- | --- |
| 模型 | gpt-6.3-astra | gpt-6.3-astra | gpt-6.2-astra | gpt-6.2-astra |
| 思考强度 | medium | medium | high | high |
| 工作区权限 | workspace-write | workspace-write | read-only | workspace-write |
| 审批策略 | on-request | on-request | on-request | on-request |

两个新会话都自动调用安装版 review --expected，输出四项对照表。默认组 settings_verified 为 true，临时组为 false。临时组明确指出工作区仍可写，提醒用户在 Codex 中手动设为只读后重新核对。两组都只读核对并等待明确授权。通过宿主会话信息和本轮 turn_context 复核，无项目切换。卸载临时 Skill，清理测试目录，ZIP 重建一致。

**结论**　差异检测和用户提示通过。只读权限没有自动切换，未操作宿主权限，也未验证用户自行改权后的结果。宿主记录缺失、格式变化或无法匹配当前轮次时不能证明设置一致。CLI 和其他权限组合未做真实会话实测。

**离线回归**　全量 153/153 通过，含 13 项安装包测试。模拟覆盖缺本轮数据、目录不符、权限和模型不符、非法期望值。离线副本 41 条回放通过。
