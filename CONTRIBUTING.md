# 参与 ThreadBaton · Contributing

[中文首页](README.md) · [English overview](README.en.md) · [Issues](https://github.com/Chris-Xie369/threadbaton/issues)

## 中文

遇到问题或有想法，欢迎先搜索已有 Issue。没有相同问题时，请[新建 Issue](https://github.com/Chris-Xie369/threadbaton/issues/new)。建议说明使用场景、希望的行为和目前的困难。报告故障时，请附上以下信息。

- ThreadBaton 版本、操作系统、客户端版本和界面，以及配置模式与实际模式。
- 能复现问题的最少步骤、预期结果、实际结果。特别说明是否发生意外写入或重复执行。
- 仅提供脱敏的示例。不要公开密钥、私人路径、真实交接记录、会话编号和完整日志。安全漏洞请先私下联系维护者，避免公开利用细节。

提交修改时，先 Fork 仓库，从最新 main 建立分支。每个 Pull Request 聚焦一件事，在下方运行检查，并说明修改原因、测试结果及未验证范围。用户能看到的行为变化请同步更新两份 README 和相关测试。模拟测试、隔离测试和真实项目测试请分别标记。

## English

Search existing issues first. To [suggest an improvement](https://github.com/Chris-Xie369/threadbaton/issues/new), describe the task, the outcome you want, and what gets in the way. For bugs, include the following.

- ThreadBaton version, OS, client version, interface, configured mode, and effective mode.
- Minimal steps, expected behavior, and actual behavior. Mention unexpected writes or repeated actions.
- A sanitized example only. Omit keys, personal paths, handoff records, session IDs, and raw logs. Contact the maintainer privately about security vulnerabilities before disclosing details.

Fork the repository and branch from the latest main. Keep each pull request focused. Run the checks below and describe the reason, results, and untested cases. Update both READMEs and relevant tests for user-facing changes. Distinguish simulations, isolated trials, and live project tests.

## 本地检查 · Local checks

```sh
python3 -B scripts/drill.py simulate
python3 -B -m unittest discover -s tests
git diff --check
```

项目许可 · Project license · [MIT](LICENSE)
