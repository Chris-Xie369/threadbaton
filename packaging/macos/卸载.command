#!/bin/bash
set -eu
cd "$(dirname "$0")"
root=${1:-$(/usr/bin/osascript -e 'POSIX path of (choose folder with prompt "选择要卸载 ThreadBaton 的项目根目录")')}
[[ -d "$root" ]] || exit 1
root=$(cd "$root" && pwd -P)
[[ "$root" != / && "$root" != "$HOME" ]] || exit 1
dest="$root/.agents/skills/threadbaton"
for entry in "$root/.agents" "$root/.agents/skills" "$dest" "$dest/agents" "$dest/scripts" "$dest/scripts/desktop.js" "$dest/scripts/coordinator.py" "$dest/scripts/handoff_files.py" "$dest/scripts/coordination.py" "$dest/scripts/desktop_observer.py" "$dest/scripts/commands.py" "$dest/scripts/store.py" "$dest/scripts/next_session.py" "$dest/SKILL.md" "$dest/agents/openai.yaml"; do
  [[ ! -L "$entry" ]] || { echo "发现符号链接，未卸载。"; exit 1; }
done
for file in scripts/desktop.js scripts/coordinator.py scripts/handoff_files.py scripts/coordination.py scripts/desktop_observer.py scripts/commands.py scripts/store.py scripts/next_session.py SKILL.md agents/openai.yaml; do
  cmp -s "threadbaton/$file" "$dest/$file" || { echo "文件缺失或有修改，未卸载。"; exit 1; }
done
rm "$dest/scripts/desktop.js" "$dest/scripts/coordinator.py" "$dest/scripts/handoff_files.py" "$dest/scripts/coordination.py" "$dest/scripts/desktop_observer.py" "$dest/scripts/commands.py" "$dest/scripts/store.py" "$dest/scripts/next_session.py" "$dest/SKILL.md" "$dest/agents/openai.yaml"
rmdir "$dest/scripts" "$dest/agents" "$dest" 2>/dev/null || true
echo "已移除本版 Skill 文件，其他文件和交接记录保留。"
