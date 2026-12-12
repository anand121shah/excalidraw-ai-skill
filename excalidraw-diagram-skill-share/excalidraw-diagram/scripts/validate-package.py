#!/usr/bin/env python3
"""Validate the Excalidraw skill package and its icon libraries."""

import json
import sys
import argparse
from pathlib import Path
from typing import List


def fail(errors: List[str], message: str) -> None:
    errors.append(message)


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate the Excalidraw skill package")
    parser.add_argument("--installed", action="store_true", help="Require resolved installation paths")
    args = parser.parse_args()

    skill_root = Path(__file__).resolve().parents[1]
    errors: List[str] = []
    required_files = [
        skill_root / "SKILL.md",
        skill_root / "references" / "design-system.md",
        skill_root / "references" / "templates.md",
        skill_root / "references" / "icon-catalog.md",
        skill_root / "references" / "editor-mechanics.md",
        skill_root / "scripts" / "helpers.js",
        skill_root / "scripts" / "save-scene.ps1",
        skill_root / "assets" / "libraries" / "catalog.json",
    ]
    for path in required_files:
        if not path.is_file():
            fail(errors, f"missing required file: {path.relative_to(skill_root)}")

    skill_text = (skill_root / "SKILL.md").read_text(encoding="utf-8") if (skill_root / "SKILL.md").is_file() else ""
    if args.installed and "{{SKILL_DIR" in skill_text:
        fail(errors, "SKILL.md contains unresolved {{SKILL_DIR...}} placeholders")

    libraries_dir = skill_root / "assets" / "libraries"
    library_files = sorted(libraries_dir.glob("*.excalidrawlib"))
    if len(library_files) != 3:
        fail(errors, f"expected 3 .excalidrawlib files, found {len(library_files)}")

    catalog_path = libraries_dir / "catalog.json"
    catalog = None
    if catalog_path.is_file():
        try:
            catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            fail(errors, f"invalid catalog.json: {exc}")

    catalog_packs = {pack["id"]: pack for pack in catalog.get("packs", [])} if catalog else {}
    icon_count = 0
    for library_path in library_files:
        try:
            library = json.loads(library_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            fail(errors, f"invalid JSON in {library_path.name}: {exc}")
            continue

        if library.get("type") != "excalidrawlib":
            fail(errors, f"{library_path.name}: type is not excalidrawlib")

        items = library.get("libraryItems")
        if not isinstance(items, list):
            fail(errors, f"{library_path.name}: libraryItems is missing or not a list")
            continue

        ids = [item.get("id") for item in items]
        if any(not isinstance(icon_id, str) or not icon_id for icon_id in ids):
            fail(errors, f"{library_path.name}: one or more library items has no valid id")
            continue
        if len(ids) != len(set(ids)):
            fail(errors, f"{library_path.name}: duplicate library item ids")

        pack_id = library_path.name[:4]
        pack = catalog_packs.get(pack_id)
        if not pack:
            fail(errors, f"{pack_id}: pack missing from catalog")
        elif pack.get("icons") != len(items):
            fail(errors, f"{pack_id}: catalog says {pack.get('icons')} icons, library has {len(items)}")
        expected_ids = {f"{pack_id}-icon-{i:02}" for i in range(1, len(items) + 1)}
        if set(ids) != expected_ids:
            fail(errors, f"{pack_id}: library icon IDs do not match the expected sequence")
        icon_count += len(items)

    if icon_count != 54:
        fail(errors, f"expected 54 library icons, found {icon_count}")

    if errors:
        print("Package validation failed:")
        for error in errors:
            print(f"- {error}")
        return 1

    print(f"Package validation passed: 3 packs, {icon_count} icons.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
