import json
import sys
import subprocess
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile
from scripts.build_skill import NAME, ROOT, build


class PackageTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        base = Path(temp.name)
        self.root = base / "项目 with spaces"
        self.root.mkdir()
        self.pkg = base / NAME
        build(base / "trial.zip")
        with ZipFile(base / "trial.zip") as z:
            self.assertEqual(len(z.namelist()), 7)
            self.assertEqual(z.read(NAME + "/LICENSE"), (ROOT / "LICENSE").read_bytes())
            for item in z.infolist():
                self.assertTrue(item.filename.startswith(NAME + "/"))
                if item.filename.endswith(".command"):
                    self.assertTrue((item.external_attr >> 16) & 0o100)
            z.extractall(base)

    def invoke(self, verb, ok=True):
        result = subprocess.run(
            ["/bin/bash", str(self.pkg / (verb + ".command")), str(self.root)],
            capture_output=True,
        )
        self.assertEqual(result.returncode == 0, ok, result.stderr)

    def test_install_remove(self):
        self.invoke("安装")
        skill = self.root / ".agents/skills/threadbaton"
        self.assertEqual(
            (skill / "SKILL.md").read_bytes(),
            (self.pkg / "threadbaton/SKILL.md").read_bytes(),
        )
        self.invoke("安装", False)
        (skill / "notes").write_text("personal")
        self.invoke("卸载")
        self.assertFalse((skill / "SKILL.md").exists())
        self.assertEqual((skill / "notes").read_text(), "personal")

    def test_changed_files_preserved(self):
        self.invoke("安装")
        file = self.root / ".agents/skills/threadbaton/SKILL.md"
        file.write_text("edited")
        self.invoke("卸载", False)
        self.assertEqual(file.read_text(), "edited")

    def test_symlink_refused(self):
        other = self.root / "other"
        other.mkdir()
        (self.root / ".agents").symlink_to(other)
        self.invoke("安装", False)
        self.assertFalse(list(other.iterdir()))

    def command(self, *args, surface="desktop", ok=True):
        result = subprocess.run(
            [sys.executable, "-IB", ".agents/skills/threadbaton/scripts/commands.py",
             *args, "--surface", surface], cwd=self.root, capture_output=True, text=True,
        )
        self.assertEqual(result.returncode == 0, ok, result.stderr)
        return result.stdout

    def test_installed_commands_without_checkout(self):
        self.invoke("安装")
        profile = self.root / ".threadbaton.json"
        self.assertIn("mode assisted", self.command("help"))
        self.assertEqual(json.loads(self.command("status"))["effective_mode"], "manual")
        self.assertFalse(profile.exists())
        for mode, action in (("assisted", "confirm"), ("automatic", "continue"), ("manual", "wait")):
            self.command("mode", mode)
            self.assertEqual(json.loads(self.command("查看模式"))["configured_mode"], mode)
            result = json.loads(self.command("handoff", "--native-available"))
            self.assertEqual(result["after_review"], action)
        self.invoke("卸载")
        self.assertTrue(profile.exists())
        self.assertFalse((self.root / ".agents/skills/threadbaton").exists())

    def test_cli_fallback_and_surface_guard(self):
        self.invoke("安装")
        self.command("设置模式", "automatic", surface="cli")
        state = json.loads(self.command("交接", surface="cli"))
        self.assertEqual(state["configured_mode"], "automatic")
        self.assertEqual(state["effective_mode"], "manual")
        self.assertEqual(state["after_review"], "wait")
        self.command("mode", "manual", ok=False)
        self.assertEqual(json.loads(self.command("status", surface="cli"))["configured_mode"], "automatic")

    def test_invalid_input_and_profile_preserved(self):
        self.invoke("安装")
        path = self.root / ".threadbaton.json"
        for args in (("mode",), ("mode", "auto"), ("status", "automatic"), ("unknown",)):
            self.command(*args, ok=False)
        self.assertFalse(path.exists())
        path.write_text("broken")
        self.command("mode", "manual", ok=False)
        self.assertEqual(path.read_text(), "broken")
        path.unlink()
        target = self.root / "personal"
        target.write_text("{}")
        path.symlink_to(target)
        self.command("mode", "automatic", ok=False)
        self.assertEqual(target.read_text(), "{}")
