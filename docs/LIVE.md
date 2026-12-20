# CH-03 · 隔离实机演练

[验收结果](evidence/CH-03.md) · [平台限制](PLATFORMS.md) · [手动接棒](../templates/RESUME.md)

本文两条命令仅验证压缩和信号。自动移交另见 [CH-04 实机步骤及限制](evidence/CH-04.md)、[进程中断](evidence/CH-04-RECOVERY.md)和[自动压缩对照](evidence/CH-05.md)。

这两个入口会真正调用已配置的模型服务，可能消耗配额。只有明确允许创建测试会话和临时 Hook 时才使用。日常回归用 `python3 -B -m unittest discover -s tests -v`，不会启动模型。以下命令从项目根目录运行，已测试 macOS、Python 3.9.6。

## Codex

```sh
python3 -B scripts/codex_probe.py --live
```

[演练脚本](../scripts/codex_probe.py)用独立 CODEX_HOME 和空工作区运行 stdio App Server。若用户已有文件登录，临时目录通过符号链接复用 auth.json，不复制认证正文，不加载用户 config.toml 和 hooks.json。运行期间该临时环境可以使用现有身份，请仅运行已检查的脚本。只核准临时目录中逐条核对过的两条 Hook。脚本使用合成文本、只读沙箱、有限轮次和进程超时。退出时关掉服务，移除临时配置、会话和数据库。

输出为过滤后的 JSON。检查 matched、removed、local_count、hooks 以及 timeline。若本机模型和上下文差异导致没有自动压缩、历史缺失或 Hook 不匹配，按未通过处理。不要拿其他版本的计数代替本机结果。脚本不会自动重试模型请求。

已有自建客户端可复用 [CodexObserver](../threadbaton/codex.py)。用 CH-02 初始化的库、工作区别名、任务别名和实际主会话 ID 构造实例。仅确定干净启动时传 fresh=True，恢复用 False 并对照宿主历史。每个主会话只绑定一个有序通知流，调用 notify(method, params)。本机发起手动压缩前设置 manual=True，轮次结束后自动清除。这个来源判定只适用于调用方能确定所有手动请求的环境。使用返回的 state.actions 获取计数提醒。usage 为诊断信息，不应自行转换成预警信号。

## Claude Code

```sh
LAB="$(mktemp -d)"
python3 -B scripts/claude_probe.py --live --report "$LAB/claude.json"
```

[演练脚本](../scripts/claude_probe.py)使用独立 CLAUDE_CONFIG_DIR、临时 settings 和新的会话 ID。需要当前进程可用的服务认证与模型路由，默认不加载用户级配置。如果路由只配置在用户设置中，可在启动进程时仅传入所需的服务环境变量。不要把凭据放入命令参数、演练报告或仓库。

仅信任本次生成的空工作区。进入终端后等状态栏首次出现，发送简短问题，等回答后执行 `/compact`。压缩完成后再次发送短问题，再执行一次 `/compact`。每次等状态栏刷新，最后用 `/exit` 正常退出。脚本只收集观察结果，退出码不能代替验收。查看报告是否有两对前后事件、一次 prepare、local_count 为 2、removed 为 true，空值及旧读数均无动作。

[Claude 适配器](../threadbaton/claude.py)只绑定事先指定的根会话。回调只记录必要字段，报告留在指定位置，正常退出会清理临时环境。不要把演练用的 statusLine 覆盖到个人设置。本页两个 CH-03 脚本均未启用真实百分比触发，遇到信号缺失仍可使用[手动提示](../templates/RESUME.md)。`threadbaton/claude_relay.py` 提供能力门控的 CLI 宿主，只有完成隔离宿主演练并显式设置 `verified=True` 才会允许自动路径。

Codex 桌面端自动接棒的隔离能力探针为：

```sh
python3 -B scripts/codex_desktop_probe.py --live --report /tmp/threadbaton-codex-desktop.json
```

当前探针只确认诊断边界，不启动桌面会话、不修改用户项目。旧会话停止、新桌面会话创建、只读核对和写入租约尚未得到宿主控制接口证明，因此结果保持手动模式。
