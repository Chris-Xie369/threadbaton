# ThreadBaton 0.4.0 发布验收

2026-12-22 · macOS 27.2.1 · Python 3.9.6 · 基于 7f1cb0b

| 检查 | 结果 |
| --- | --- |
| 隔离源码副本 | `python3 -B -m unittest discover -v -s tests` 通过 153/153，含 13 项安装包测试 |
| 模拟 | `python3 -B scripts/drill.py simulate` 正常完成，未使用真实会话 |
| 构建 | `python3 -B scripts/build_skill.py` 两次构建和隔离副本构建的 ZIP 逐字节相同 |
| 包内容 | 9 项 CRC 通过。忽略顶层版本目录，与 preview.2 相比仅「先读我.txt」变化，安装脚本、Skill 和许可证均一致 |
| 空项目实装 | ditto 解压正式 ZIP，用含中文和空格的路径调用安装脚本，五个文件与包内一致。默认手动，查询不写配置，切换辅助后卸载，Skill 目录已移除，配置逐字节保留 |

正式包 `ThreadBaton-0.4.0-macOS.zip` 的 SHA-256 为
`ecaf0f828507ff33afb9195821689ccc4ec20b200ecd47b795eadb9f940d0228`。

结论为通过。真实 Desktop 结果沿用 [preview.2 设置核对](settings-review.md)，本轮未新开聊天或测试 Finder 双击。安装包未签名、未公证。系统权限由用户设置，无法确认自动接棒条件时回退手动。未验证无人值守强制停写。
