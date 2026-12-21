# ThreadBaton

[中文](README.md) · **English** · [Download for macOS](dist/ThreadBaton-0.3.1-preview.1-macOS.zip) · [Issues](https://github.com/Chris-Xie369/threadbaton/issues) · [MIT](LICENSE)

ThreadBaton helps you move an unfinished coding task to a fresh Codex session. The new session checks the project first. You choose whether it waits, asks for confirmation, or continues immediately.

Suppose you fixed an export bug. Unit tests passed and integration tests are still running. A useful handoff might say “Keep the current changes. Check the existing test run. If it fails, limit edits to the export module.” The next session knows where to start and which work to leave alone.

## Your first handoff

The current source preview is **0.3.1-preview.1**. Start with a manual handoff in Codex Desktop on macOS. The installer and Skill commands below use their original Chinese labels.

1. Extract the [project Skill](dist/ThreadBaton-0.3.1-preview.1-macOS.zip), open **安装.command** (Install), and select the project root. It places two files under `.agents/skills/threadbaton/` in that project. Installation requires neither Python nor administrator privileges.
2. Open the same project in Codex and send `$threadbaton 自检` (self-check). Verify the project, interface, and effective mode. If Codex cannot find the Skill, try a new chat in that project.
3. Send `$threadbaton 准备交接` (prepare handoff) in the original chat. Review the record and remove credentials and unrelated details.
4. Open a blank chat in the same project and working directory. Paste the entire block, including its first line, `$threadbaton 只读接手` (read-only review).
5. Review the response. Once the old session has stopped writing and background tasks are accounted for, say “Take over. Perform only the next step we reviewed and verify the result.”

If macOS blocks the script, copy the extracted `threadbaton` folder into the project's `.agents/skills/` directory. Avoid overwriting an existing installation. To remove the Skill, open **卸载.command** (Uninstall) and select the same project. Modified files are preserved.

## Handoff modes

| Mode | After read-only checks pass | When to use it |
| --- | --- | --- |
| `manual` (default) | Reports findings and waits for explicit authorization | First use or close review |
| `assisted` | Asks whether to proceed and waits for confirmation | A reminder at each handoff |
| `automatic` | Continues the next authorized step immediately | Clear scope and no competing writer |

In Codex Desktop with native session creation available, send `$threadbaton 自动接棒` to initiate an automatic handoff. In projects with the helper scripts, use `$threadbaton 设置模式 assisted` to select assisted mode and `$threadbaton 查看模式` to check the effective mode. **The installer ships the Skill only.** The Python configuration tools live in the source repository. See [mode settings](docs/MODES.md).

## What travels with the task

- The goal, latest corrections, permissions, open decisions, and explicit pauses.
- Project identity, branch, commit, local changes and ownership, plus checks that passed, failed, or remain untested.
- Running tasks, how to inspect them, the next step, and how to verify it. Native handoff also checks the model, reasoning effort, persistent mode, and goal mode.

A native handoff starts a new session in the same project without copying chat history. If the project ID, absolute working directory, Git root, or settings cannot be verified, automatic execution stops and manual handoff remains available. Check any uncertain write before retrying.

## Scope and privacy

- [Three live Desktop trials](docs/evidence/desktop-modes.md) covered writing, reading, and removing a temporary file. [Codex CLI trials](docs/evidence/CH-04.md) ran in isolation. Automatic handoff stays within one interface and agent.
- The Skill has no background service. It cannot lock files or force the old chat to close. Automatic mode governs what happens after verification. Installation alone does not monitor context or schedule new chats.
- Codex still uses its model service. Keep real records outside the repository. Remove chats, keys, personal paths, and session IDs from public reports.

## Development

With Git and Python 3 installed, run the following from a terminal. The offline drill uses a fictional project and requires no Codex login.

```sh
git clone https://github.com/Chris-Xie369/threadbaton.git
cd threadbaton
python3 -B scripts/drill.py simulate
python3 -B -m unittest discover -s tests
```

Further reading (primarily in Chinese) · [Offline setup](docs/LOCAL.md) · [Template](templates/HANDOFF.template.md) · [Example](examples/HANDOFF.example.md) · [Replay](docs/MONITOR.md) · [Design](docs/PLAN.md) · [Platforms](docs/PLATFORMS.md) · [Acceptance](docs/ACCEPTANCE.md) · [Progress](docs/PROGRESS.md) · [Changelog](docs/CHANGELOG.md)

## Contributing and license

[Report a bug or suggest an improvement](https://github.com/Chris-Xie369/threadbaton/issues/new) in English or Chinese. Code, documentation, and test contributions are welcome. See [Contributing](CONTRIBUTING.md).

Released under the [MIT License](LICENSE). Keep the copyright and permission notices when redistributing the software or substantial portions of it.
