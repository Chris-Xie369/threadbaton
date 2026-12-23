# ThreadBaton

[中文](README.md) · **English** · [Download for macOS](dist/ThreadBaton-0.5.0-macOS.zip) · [Issues](https://github.com/Chris-Xie369/threadbaton/issues) · [MIT](LICENSE)

ThreadBaton helps you move an unfinished coding task to a fresh Codex session. The new session checks the project first. You choose whether it waits, asks for confirmation, or continues immediately.

Suppose you fixed an export bug. Unit tests passed and integration tests are still running. A useful handoff might say “Keep the current changes. Check the existing test run. If it fails, limit edits to the export module.” The next session knows where to start and which work to leave alone.

## Your first handoff

The current release is **0.5.0**. Start with a manual handoff in Codex Desktop on macOS. The installer uses Chinese labels. Chat commands support English and Chinese.

1. Extract the [project Skill](dist/ThreadBaton-0.5.0-macOS.zip), open **安装.command** (Install), and select the project root. It places eleven files under `.agents/skills/threadbaton/` in that project. Installation requires neither Python nor administrator privileges.
2. Open the same project in Codex and send `$threadbaton check`. Verify the project, interface, and effective mode. If Codex cannot find the Skill, try a new chat in that project.
3. Send `$threadbaton prepare` in the original chat. Review the record and remove credentials and unrelated details.
4. Open a blank chat in the same project and working directory. Paste the entire block, including the read-only review command on the first line (`$threadbaton review` or `$threadbaton 只读接手`).
5. Review the response. Once the old session has stopped writing and background tasks are accounted for, say “Take over. Perform only the next step we reviewed and verify the result.”

If macOS blocks the script, copy the extracted `threadbaton` folder into the project's `.agents/skills/` directory. Avoid overwriting an existing installation. To remove the Skill, open **卸载.command** (Uninstall) and select the same project. Modified files are preserved.

## New in 0.5.0 · Foreground CLI relay

Approve a list of steps and new files once. For example, A implements a fee rule, B adds totals, and C builds the command line. Each worker receives the latest requirements and earlier outputs. The coordinator waits for the worker to exit, verifies the checkout, checks the proposal and creates the approved files before starting the next step. It refuses to overwrite existing files.

Install the Skill in a separate Git project with an initial commit. Use Python 3.9+ and a signed-in Codex CLI. Keep Desktop projects on their original interface. Save this example as a new `plan.json` file. It checks syntax and leaves generated code unexecuted.

```json
{
  "goal": "Convert integer hours to minutes using the Python standard library.",
  "switch": "milestone",
  "check": "syntax",
  "steps": [
    {"task": "Write to_minutes(hours). Raise ValueError for negatives.", "files": ["minutes.py"]},
    {"task": "Document the resulting function with two examples.", "files": ["minutes-guide.md"]}
  ]
}
```

Run these commands in the project root.

```sh
python3 -IB .agents/skills/threadbaton/scripts/commands.py mode automatic --surface cli
python3 -IB .agents/skills/threadbaton/scripts/cli_relay.py preview plan.json
```

Review the root, plan and filenames. Replace `CODE` with the preview’s `confirm` value. Keep the terminal open. Each step calls the model.

```sh
python3 -IB .agents/skills/threadbaton/scripts/cli_relay.py run plan.json --confirm CODE
```

From the same directory in another terminal, use the same script with `status` to obtain a checkpoint. Use `pause --checkpoint ID`, `resume --checkpoint ID` or `stop --checkpoint ID`. Stopping revokes future actions. Check outstanding requests and files before any retry. Keep secrets out of the plan and generated files. [Three live CLI examples](docs/evidence/cli-07/README.md) · [Release checks](docs/evidence/release-0.5.0.md)

**Desktop coordination is experimental.** The host [blocked chat creation](docs/evidence/rc-0.5.0-desktop.md) during acceptance. Use manual handoff when approval is unavailable. ThreadBaton never switches to CLI automatically or takes over an existing chat in the background based on a context percentage.

## Handoff modes

| Mode | After read-only checks pass | When to use it |
| --- | --- | --- |
| `manual` (default) | Reports findings and waits for explicit authorization | First use or close review |
| `assisted` | Asks whether to proceed and waits for confirmation | A reminder at each handoff |
| `automatic` | Continues the next authorized step immediately | Clear scope and no competing writer |

Enter these commands in Codex chat. The first mode change binds the project to the current interface and saves the preference in `.threadbaton.json` at the project root. To upgrade, uninstall with the previous package first. Your preference is preserved.

| Command | Action |
| --- | --- |
| `$threadbaton help` | List commands and examples |
| `$threadbaton check` | Check the project and Skill |
| `$threadbaton prepare` | Prepare a manual handoff |
| `$threadbaton review` | Review a supplied record and wait for authorization |
| `$threadbaton policy` | Show this project's policy |
| `$threadbaton policy set --limit 3` | Change the number of completed compactions |
| `$threadbaton policy set --threshold 80` | Change the warning percentage |
| `$threadbaton policy reset` | Restore 2 compactions and 75% without clearing history |
| `$threadbaton status` | Show configured mode, effective mode and fallback reason |
| `$threadbaton mode manual` | Select manual mode |
| `$threadbaton mode assisted` | Select assisted mode |
| `$threadbaton mode automatic` | Select automatic mode |
| `$threadbaton handoff` | Start a handoff in the effective mode |

The installer includes the configuration helper. Reading and saving modes or policies requires Python 3.9 or later and works without a source checkout. Chinese commands remain available. Selecting a mode does not start a handoff. If native support is unverified, the automatic preference is preserved but the session falls back to manual. [Mode details](docs/MODES.md)

## When to prepare and warn

After two confirmed compactions, prepare the draft and discard the old reading. Warn when a fresh reading of the new window reaches 75% or the next step is expected to reach it. Without reliable readings, usage stays unknown. The Skill has no background listener.

Set either value or both. The limit must be a positive integer. The percentage can be fractional, above 0 and at most 100. Policies are local to your account and keyed by the resolved project path. Moving a project gives it a new policy location. Uninstalling preserves preferences.

## Change just the next manual handoff

Try `$threadbaton handoff manual --effort high --run-mode read-only`. Add `--model MODEL` with an available model ID if needed. Omitted settings carry over. The project preference stays unchanged. Run modes are `default`, `read-only`, `workspace-write`, `full-access` and `auto-approve`.

Before handoff, compare current and requested settings. On arrival the Skill checks this Desktop turn’s local metadata for model, effort, workspace permissions and approval policy. Missing or different values pause the handoff. Adjust permissions yourself in Codex and recheck.

If you open the chat yourself, select the requested settings in Codex. If you explicitly ask Desktop to open it, the host can pass the model and thinking effort. Check actual permissions in Codex yourself. Manual handoff always waits for your explicit authorization.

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
