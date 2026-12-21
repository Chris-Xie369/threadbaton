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
            self.assertEqual(len(z.namelist()), 6)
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
