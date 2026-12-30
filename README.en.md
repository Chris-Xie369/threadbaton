# ThreadBaton

[中文](README.md) · **English** · [Download 0.5.1 for macOS](https://github.com/Chris-Xie369/threadbaton/releases/download/v0.5.1/ThreadBaton-0.5.1-macOS.zip) · [Issues](https://github.com/Chris-Xie369/threadbaton/issues) · [MIT](LICENSE)

**Continue an unfinished coding task in a fresh chat.** The handoff records the latest instructions, edits to preserve, checks already run and the next step. If a test is running, the new chat can look up its result before starting another run.

**0.5.1 is in maintenance.** If a handoff misses an instruction, repeats work or opens the wrong project, please [report a minimal example](CONTRIBUTING.md#english) with sensitive details removed.

**New in 0.5.1.** Both chats check the repository, worktree, branch or detached state and commit. A different checkout stops the handoff even at the same commit.

## Your first handoff

Use **0.5.1** in Codex Desktop or Codex CLI. Stay in the same interface. Extract the ZIP, open **安装.command** (Install) and select your project root. Run `$threadbaton check` in that project. The helper commands require Python 3.9+. For plain text without installation, use the [manual prompts](templates/RESUME.md#plain-text-in-english).

When upgrading, uninstall with the old package first. Use 0.5.1 in both chats, prepare a fresh handoff and keep both JSON lines. Git checks require support for `git worktree list --porcelain -z`.

1. **In the original chat**, send `$threadbaton prepare`. Review the reply and remove secrets.
2. **In a blank chat**, open the same project and directory. Paste the whole block starting with `$threadbaton review`. Check the project, local edits, settings and pending work in the reply.
3. **Authorize one step** once the old chat and background jobs have stopped writing or are isolated. Say “Take over. Perform only the next step we reviewed and verify the result.”

If anything has changed or an action has an unknown outcome, stop and check it. A review instruction cannot lock files. Keep real handoffs private and outside the repository.

## Handoff modes

| Mode | What happens after verification |
| --- | --- |
| Manual (default) | Waits for explicit permission. |
| Assisted | Asks you to confirm and waits. |
| Automatic | Continues the authorized step only when the host and permissions have been verified. |

Use `$threadbaton help` for commands and `$threadbaton status` for the effective mode. Installation starts no background service. The CLI can also deliver new files in approved steps while the terminal stays open. Desktop coordination remains experimental. If the coordinator disconnects or a request has no clear result, check the original task before taking any further action. Unattended handoff is disabled. Native handoff in other assistants remains unverified.

<details>
<summary>Optional CLI example for an isolated project</summary>

The full suite passed on macOS system Python 3.9.6. Some Python 3.14 builds cannot open the foreground relay database. See the [compatibility results](docs/evidence/worktree-0.5.1.md).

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

From the same directory in another terminal, use the same script with `status` to obtain a checkpoint. Use `pause --checkpoint ID`, `resume --checkpoint ID` or `stop --checkpoint ID`. Stopping revokes future actions. Check outstanding requests and files before any retry. Keep secrets out of the plan and generated files. [Three live CLI examples](docs/evidence/cli-07/README.md) · [Release checks](docs/evidence/worktree-0.5.1.md)

</details>

<details>
<summary>Install manually, upgrade or remove</summary>

If macOS blocks the script, copy the extracted `threadbaton` folder into the project's `.agents/skills/` directory. Avoid overwriting an existing installation. To remove the Skill, open **卸载.command** (Uninstall) and select the same project. Use the old package to uninstall before upgrading. Modified files and preferences are preserved.

</details>

[Project scope](docs/GOALS.md) · [Modes and commands](docs/MODES.md) · [Offline setup](docs/LOCAL.md) · [Contributing](CONTRIBUTING.md) · [MIT License](LICENSE)
