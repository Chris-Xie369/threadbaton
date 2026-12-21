"""Project-local Skill commands. Session creation stays with the host."""
import argparse
import json
import os
from pathlib import Path
import tempfile

MODES = ("manual", "assisted", "automatic")
ALIASES = {"帮助": "help", "查看模式": "status", "设置模式": "mode", "交接": "handoff"}


def read(path, surface):
    if path.is_symlink():
        raise ValueError("Refusing linked profile")
    data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    if not isinstance(data, dict):
        raise ValueError("Invalid profile")
    for key, default in (("agent", "codex"), ("surface", surface), ("mode", "manual"),
                         ("allow_cross_surface", False)):
        data.setdefault(key, default)
    if (data["agent"] != "codex" or data["surface"] != surface
            or data["allow_cross_surface"] is not False or data["mode"] not in MODES
            or data.get("desktop_bridge", "none") not in ("none", "app-server")):
        raise ValueError("Invalid profile or different agent/interface")
    return data


def save(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, mode="w", encoding="utf-8",
                                     delete=False) as tmp:
        name = Path(tmp.name)
        try:
            json.dump(data, tmp, ensure_ascii=False, indent=2)
            tmp.write("\n")
            tmp.close()
            os.replace(name, path)
        finally:
            name.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=("help", "status", "mode", "handoff", *ALIASES))
    parser.add_argument("value", nargs="?", choices=MODES)
    parser.add_argument("--surface", choices=("desktop", "cli"), required=True)
    parser.add_argument("--native-available", action="store_true",
                        help="Host has verified same-interface native takeover support")
    args = parser.parse_args()
    command = ALIASES.get(args.command, args.command)
    if (command == "mode") != (args.value is not None):
        parser.error("Only mode takes one value: manual, assisted or automatic")
    if command == "help":
        print("$threadbaton help | status | mode manual | mode assisted | mode automatic | handoff")
        return
    path = Path.cwd() / ".threadbaton.json"
    try:
        data = read(path, args.surface)
        if command == "mode":
            data["mode"] = args.value
            save(path, data)
            data = read(path, args.surface)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    mode = data["mode"]
    fallback = mode == "automatic" and not args.native_available
    effective = "manual" if fallback else mode
    result = dict(agent=data["agent"], surface=args.surface, configured_mode=mode,
                  effective_mode=effective, reason="native_unverified" if fallback else None)
    if command == "handoff":
        result["after_review"] = {"manual": "wait", "assisted": "confirm",
                                  "automatic": "continue"}[effective]
    print(json.dumps(result))


if __name__ == "__main__":
    main()
