#!/bin/bash
set -eu
cd "$(dirname "$0")"
root=${1:-$(/usr/bin/osascript -e 'POSIX path of (choose folder with prompt "选择要使用 ThreadBaton 的项目根目录")')}
[[ -d "$root" && "$root" != / && "$root" != "$HOME" && "$root" != "$HOME/" ]] || { echo "请选择具体项目目录。"; exit 1; }
root=$(cd "$root" && pwd -P)
[[ "$root" != / && "$root" != "$HOME" ]] || exit 1
for dir in "$root/.agents" "$root/.agents/skills"; do
  [[ ! -L "$dir" ]] || { echo "发现符号链接，未安装。"; exit 1; }
  mkdir -p "$dir"
done
dest="$root/.agents/skills/threadbaton"
if [[ -e "$dest" || -L "$dest" ]]; then
  echo "已有同名 Skill，未覆盖。请先核对原文件。"
  exit 1
fi
mkdir "$dest"
mkdir "$dest/agents" "$dest/scripts"
cp threadbaton/scripts/cli_relay.py threadbaton/scripts/desktop.js threadbaton/scripts/coordinator.py threadbaton/scripts/handoff_files.py threadbaton/scripts/coordination.py threadbaton/scripts/desktop_observer.py threadbaton/scripts/commands.py threadbaton/scripts/store.py threadbaton/scripts/next_session.py threadbaton/scripts/worktree.py "$dest/scripts/"
cp threadbaton/agents/openai.yaml "$dest/agents/"
cp threadbaton/SKILL.md "$dest/"
echo "已安装到 $dest"
echo '在 Codex 打开该项目，输入 $threadbaton help'
