#!/usr/bin/env python3
"""Cross-platform installer for the Excalidraw diagram skill."""

import argparse
import json
import shutil
import sys
from pathlib import Path
from subprocess import run


def main() -> int:
    parser = argparse.ArgumentParser(description="Install the Excalidraw diagram skill")
    parser.add_argument("--claude", action="store_true", help="Also install for Claude")
    parser.add_argument("--force", action="store_true", help="Replace an existing installation")
    args = parser.parse_args()

    package_dir = Path(__file__).resolve().parent
    skill_dir = package_dir / "excalidraw-diagram"
    skill_file = skill_dir / "SKILL.md"
    if not skill_file.is_file():
        print(f"SKILL.md not found next to this script: {skill_file}", file=sys.stderr)
        return 1

    home = Path.home()
    roots = [home / ".copilot" / "skills"]
    if args.claude:
        roots.append(home / ".claude" / "skills")

    if not args.force:
        for root in roots:
            destination = root / "excalidraw-diagram"
            if destination.exists():
                print(
                    f"Already installed at {destination}. Re-run with --force to replace it.",
                    file=sys.stderr,
                )
                return 1

    for root in roots:
        destination = root / "excalidraw-diagram"
        if destination.exists():
            shutil.rmtree(destination)

        root.mkdir(parents=True, exist_ok=True)
        shutil.copytree(skill_dir, destination)

        skill_text = (destination / "SKILL.md").read_text(encoding="utf-8")
        js_path = json.dumps(str(destination), ensure_ascii=True)[1:-1].replace("'", "\\'")
        skill_text = skill_text.replace("{{SKILL_DIR_JS}}", js_path)
        skill_text = skill_text.replace("{{SKILL_DIR}}", str(destination))
        (destination / "SKILL.md").write_text(skill_text, encoding="utf-8")

        libraries = list((destination / "assets" / "libraries").glob("*.excalidrawlib"))
        if "{{SKILL_DIR" in skill_text or len(libraries) != 3:
            print(f"Install check failed at {destination} (libraries={len(libraries)}).", file=sys.stderr)
            return 1

        validator = destination / "scripts" / "validate-package.py"
        validation = run(
            [sys.executable, str(validator), "--installed"],
            capture_output=True,
            text=True,
        )
        if validation.returncode != 0:
            print(validation.stdout + validation.stderr, file=sys.stderr)
            shutil.rmtree(destination)
            return 1

        print(f"Installed -> {destination}  (3 icon packs, paths set)")

    print("Done. Restart VS Code (or start a new Copilot chat) so the skill is picked up.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
