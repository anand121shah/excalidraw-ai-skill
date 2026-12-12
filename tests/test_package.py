import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SKILL_ROOT = ROOT / "excalidraw-diagram-skill-share" / "excalidraw-diagram"
LIBRARIES = SKILL_ROOT / "assets" / "libraries"


class PackageTests(unittest.TestCase):
    def test_validation_script_passes(self):
        validator = SKILL_ROOT / "scripts" / "validate-package.py"
        result = subprocess.run(
            [sys.executable, str(validator)],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_three_library_files_exist(self):
        libraries = list(LIBRARIES.glob("*.excalidrawlib"))
        self.assertEqual(len(libraries), 3)

    def test_all_libraries_have_18_unique_ids(self):
        for path in LIBRARIES.glob("*.excalidrawlib"):
            with self.subTest(library=path.name):
                library = json.loads(path.read_text(encoding="utf-8"))
                items = library["libraryItems"]
                ids = [item["id"] for item in items]
                self.assertEqual(len(items), 18)
                self.assertEqual(len(set(ids)), 18)

    def test_validator_rejects_wrong_icon_id(self):
        with tempfile.TemporaryDirectory() as temp:
            copy = Path(temp) / "skill"
            shutil.copytree(SKILL_ROOT, copy)
            library = next((copy / "assets" / "libraries").glob("*.excalidrawlib"))
            data = json.loads(library.read_text(encoding="utf-8"))
            data["libraryItems"][0]["id"] = "incorrect"
            library.write_text(json.dumps(data), encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(copy / "scripts" / "validate-package.py")],
                capture_output=True, text=True,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("icon IDs", result.stdout)

    def test_install_paths_and_existing_claude_preflight(self):
        installer = ROOT / "excalidraw-diagram-skill-share" / "install.py"
        with tempfile.TemporaryDirectory(prefix="skill-'home-") as temp:
            home = Path(temp)
            env = dict(os.environ, HOME=temp, USERPROFILE=temp)
            claude = home / ".claude" / "skills" / "excalidraw-diagram"
            claude.mkdir(parents=True)
            result = subprocess.run(
                [sys.executable, str(installer), "--claude"],
                env=env, capture_output=True, text=True,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertFalse((home / ".copilot" / "skills" / "excalidraw-diagram").exists())
            result = subprocess.run(
                [sys.executable, str(installer), "--claude", "--force"],
                env=env, capture_output=True, text=True,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            for root in (".copilot", ".claude"):
                installed = home / root / "skills" / "excalidraw-diagram"
                skill = (installed / "SKILL.md").read_text(encoding="utf-8")
                self.assertNotIn("{{SKILL_DIR", skill)
                self.assertIn("\\'home-", skill)
                self.assertIn("/scripts/helpers.js", skill)


if __name__ == "__main__":
    unittest.main()
