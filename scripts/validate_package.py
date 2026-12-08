#!/usr/bin/env python3
"""Validate the skill package and run its offline renderer checks."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "s16fo-stock-research"
MANIFEST = ROOT / "package-manifest.json"
SKIP_DIRS = {".git", ".venv", "__pycache__", "output", "reports", "dist"}


def package_files():
    return sorted(
        path for path in ROOT.rglob("*")
        if path.is_file() and not path.is_symlink() and path != MANIFEST
        and not (set(path.relative_to(ROOT).parts) & SKIP_DIRS)
        and path.suffix not in {".pyc", ".pyo", ".log"}
    )


def hashes():
    return {
        path.relative_to(ROOT).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in package_files()
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write-manifest", action="store_true", help="Record hashes after an intentional package edit")
    args = parser.parse_args()
    try:
        plugin = json.loads((ROOT / "plugin.json").read_text(encoding="utf-8"))
        assert plugin["name"] == "s16fo-stock-research"
        assert plugin["$schema"] == "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json"
        assert "mcpServers" not in plugin and not (ROOT / "mcp.json").exists(), "This package does not introduce a connector"
        marketplace = json.loads((ROOT / ".agents/plugins/marketplace.json").read_text(encoding="utf-8"))
        entries = marketplace["plugins"]
        assert marketplace["name"] == "s16fo-research" and len(entries) == 1
        entry = entries[0]
        assert entry["name"] == plugin["name"] and entry["source"]["source"] == "local"
        assert entry["source"]["path"].startswith("./") and (ROOT / entry["source"]["path"]).resolve() == ROOT
        assert entry["policy"]["installation"] == "AVAILABLE"
        assert entry["policy"]["authentication"] == "ON_INSTALL" and entry["category"] == "Productivity"

        text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        assert text.startswith("---\n") and "\n---\n" in text[4:]
        header = text.split("---", 2)[1]
        assert re.search(r"(?m)^name: s16fo-stock-research$", header)
        description = re.search(r"(?m)^description: (.+)$", header)
        assert description and len(description[1]) <= 200, "Use a skill description that fits Claude's 200-character limit"
        assert not re.search(r"\[TODO:|\[FIXME:", text), "Unfinished skill scaffold"
        for markdown in SKILL.rglob("*.md"):
            content = markdown.read_text(encoding="utf-8")
            for link in re.findall(r"\[[^\]]*\]\(([^\s)]+)\)", content):
                link = link.strip("<>")
                parsed = urlsplit(link)
                if parsed.scheme or link.startswith("#"):
                    continue
                target = (markdown.parent / unquote(parsed.path)).resolve()
                assert target.is_relative_to(SKILL.resolve()) and target.exists(), f"Missing or escaping reference: {markdown.name}: {link}"
        for role in range(6):
            assert (SKILL / f"references/roles/R{role}.md").is_file()
        for path in package_files():
            assert not path.name.startswith(".env") and "secrets" not in path.relative_to(ROOT).parts
        contents = hashes()
        data = {"schemaVersion": 1, "pluginVersion": plugin["version"], "researchStandard": "v3.3", "sha256": contents}
        if args.write_manifest:
            MANIFEST.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8", newline="\n")
        else:
            assert json.loads(MANIFEST.read_text(encoding="utf-8")) == data, "Package changed: review it, then run with --write-manifest"
        subprocess.run(
            [sys.executable, "-B", "-m", "unittest", "discover", "-s", str(SKILL / "scripts"), "-p", "test_*.py"],
            cwd=ROOT, check=True,
        )
        print(f"Validated {len(contents)} files, plugin metadata, skill references and offline renderer checks.")
        return 0
    except (AssertionError, OSError, ValueError, KeyError, subprocess.CalledProcessError) as exc:
        print(f"Package validation failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
