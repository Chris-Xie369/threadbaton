# ThreadBaton

[中文](README.md) · **English** · [Offline ZIP for macOS 0.5.1](https://github.com/Chris-Xie369/threadbaton/releases/download/v0.5.1/ThreadBaton-0.5.1-macOS.zip) · [Issues](https://github.com/Chris-Xie369/threadbaton/issues) · [MIT](LICENSE)

**Continue an unfinished coding task in a fresh chat.** The handoff records the latest instructions, edits to preserve, checks already run and the next step. If a test is running, the new chat can look up its result before starting another run.

## Online installation

**Send this line in Codex Desktop or in the Codex CLI chat.** Install once if both use the same Codex home.

```text
$skill-installer https://github.com/Chris-Xie369/threadbaton/tree/main/skills/threadbaton
```

**Or run this in a macOS terminal** after starting Codex at least once. It uses the same installer without calling a model.

```sh
python3 -B "${CODEX_HOME:-$HOME/.codex}/skills/.system/skill-installer/scripts/install-skill-from-github.py" --url https://github.com/Chris-Xie369/threadbaton/tree/main/skills/threadbaton
```

Choose one method. Send `$threadbaton check` in a project chat. Restart Codex if it does not appear. The installer stops if the destination already exists. See [Upgrade and remove](#upgrade-and-remove).

Version 0.5.1 requires Python 3.9+ and Git with `git worktree list --porcelain -z` for Git checks. Use the complete skill on `main`. The original `v0.5.1` source subdirectory lacks dependencies. The [offline ZIP](https://github.com/Chris-Xie369/threadbaton/releases/tag/v0.5.1) contains the complete skill.

## Your first handoff

Use 0.5.1 in both chats, stay in the same interface and prepare a fresh handoff. Keep both JSON lines. A different branch or worktree stops the handoff even at the same commit. You can also try the [manual prompts](templates/RESUME.md#plain-text-in-english).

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

Run these commands in the project root. For an offline project installation, set `tb_scripts=".agents/skills/threadbaton/scripts"` instead of the first line.

```sh
tb_scripts="${CODEX_HOME:-$HOME/.codex}/skills/threadbaton/scripts"
python3 -IB "$tb_scripts/commands.py" mode automatic --surface cli
python3 -IB "$tb_scripts/cli_relay.py" preview plan.json
```

Review the root, plan and filenames. Replace `CODE` with the preview’s `confirm` value. Keep the terminal open. Each step calls the model.

```sh
python3 -IB "$tb_scripts/cli_relay.py" run plan.json --confirm CODE
```

From the same directory in another terminal, use the same script with `status` to obtain a checkpoint. Use `pause --checkpoint ID`, `resume --checkpoint ID` or `stop --checkpoint ID`. Stopping revokes future actions. Check outstanding requests and files before any retry. Keep secrets out of the plan and generated files. [Three live CLI examples](docs/evidence/cli-07/README.md) · [Release checks](docs/evidence/worktree-0.5.1.md)

</details>

## Upgrade and remove

- **Online personal installation** uses `$CODEX_HOME/skills/threadbaton`, normally `~/.codex/skills/threadbaton`. After active tasks finish, ask Codex to verify the location and move only this skill outside the skills directory as a backup. Keep project settings. To upgrade or repair an incomplete install, run the installation command again.
- **Project only**. Extract the offline macOS ZIP, open 安装.command and choose your project root. Use the original 卸载.command before upgrading or to uninstall. If macOS blocks the installer, see 先读我.txt. Avoid duplicate installations.
- Desktop and CLI can share an installation. Keep each handoff in its original interface. Experimental Desktop coordination requires the project installation. Please [remove sensitive details from issue reports](CONTRIBUTING.md#english).

[Project scope](docs/GOALS.md) · [Modes and commands](docs/MODES.md) · [Offline setup](docs/LOCAL.md) · [Contributing](CONTRIBUTING.md) · [MIT License](LICENSE)
