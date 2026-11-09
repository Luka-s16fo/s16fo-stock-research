#!/usr/bin/env python3
"""Build a single-plugin compatibility ZIP for ChatGPT's New plugin uploader.

The Git checkout is a marketplace source, not an upload archive. Only the
generated Codex-format manifest and bundled skill resources enter this ZIP.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import stat
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
PREFIX = "s16fo-stock-research"


def archive_contents() -> dict[str, bytes]:
    portable = json.loads((ROOT / "plugin.json").read_text(encoding="utf-8"))
    interface = dict(portable["extensions"]["com.openai"]["interface"])
    interface.update(
        developerName="S16FO",
        category="Productivity",
        longDescription=(
            "Research listed companies using the S16FO v3.3 workflow, with "
            "editable R0-R5 role prompts, sourced evidence, actual progress "
            "and financial-summary images."
        ),
    )
    manifest = {
        "name": portable["name"],
        "version": portable["version"],
        "description": portable["description"],
        "author": {"name": "S16FO"},
        "repository": portable["repository"],
        "skills": "./skills/",
        "interface": interface,
    }
    contents = {
        ".codex-plugin/plugin.json": (json.dumps(manifest, indent=2) + "\n").encode("utf-8")
    }
    skill_root = ROOT / "skills" / PREFIX
    for path in sorted(skill_root.rglob("*")):
        relative = path.relative_to(ROOT)
        if path.is_symlink():
            raise ValueError(f"Symlink cannot be packaged: {relative}")
        if not path.is_file() or "__pycache__" in relative.parts or path.suffix in {".pyc", ".pyo"}:
            continue
        contents[relative.as_posix()] = path.read_bytes()
    if f"skills/{PREFIX}/SKILL.md" not in contents:
        raise ValueError("Missing skill entrypoint")
    return contents


def write_archive(output: Path) -> dict[str, bytes]:
    contents = archive_contents()
    # A single explicit top-level directory works with both archive-root and
    # one-folder importers. Every parent directory has an explicit ZIP entry.
    directories = {PREFIX}
    for relative in contents:
        parent = PurePosixPath(PREFIX, relative).parent
        while str(parent) != ".":
            directories.add(parent.as_posix())
            parent = parent.parent
    output.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(output, "w", compression=ZIP_DEFLATED) as archive:
        for directory in sorted(directories):
            item = ZipInfo(directory + "/", date_time=(2026, 1, 1, 0, 0, 0))
            item.create_system = 3
            item.external_attr = ((stat.S_IFDIR | 0o755) << 16) | 0x10
            archive.writestr(item, b"")
        for relative, data in sorted(contents.items()):
            item = ZipInfo(f"{PREFIX}/{relative}", date_time=(2026, 1, 1, 0, 0, 0))
            item.create_system = 3
            item.external_attr = (stat.S_IFREG | 0o644) << 16
            archive.writestr(item, data, compress_type=ZIP_DEFLATED)
    return contents


def validate_archive(output: Path, expected: dict[str, bytes]) -> None:
    with ZipFile(output) as archive:
        assert archive.testzip() is None, "Corrupt ZIP entry"
        names = archive.namelist()
        assert len(names) == len(set(names)), "Duplicate archive entry"
        assert {PurePosixPath(name).parts[0] for name in names} == {PREFIX}
        assert all("\\" not in name and ".." not in PurePosixPath(name).parts for name in names)
        files = {item.filename for item in archive.infolist() if not item.is_dir()}
        assert files == {f"{PREFIX}/{name}" for name in expected}
        manifests = [name for name in files if name.endswith("plugin.json")]
        assert manifests == [f"{PREFIX}/.codex-plugin/plugin.json"], manifests
        metadata = json.loads(archive.read(manifests[0]).decode("utf-8"))
        assert metadata["name"] == PREFIX and metadata["skills"] == "./skills/"
        assert metadata["author"]["name"] and metadata["interface"]["developerName"]
        assert not {"mcpServers", "apps", "hooks"} & metadata.keys()
        for relative, data in expected.items():
            assert archive.read(f"{PREFIX}/{relative}") == data, relative
        # Validate references against the actual extracted artifact, not just
        # the checkout, so omitted resources fail before distribution.
        with tempfile.TemporaryDirectory(prefix="s16fo-upload-check-") as directory:
            archive.extractall(directory)
            skill = Path(directory) / PREFIX / "skills" / PREFIX
            for markdown in skill.rglob("*.md"):
                for target in re.findall(r"\[[^\]]*\]\(([^\s)]+)\)", markdown.read_text(encoding="utf-8")):
                    target = target.strip("<>").split("#", 1)[0]
                    if not target or re.match(r"[a-zA-Z][a-zA-Z0-9+.-]*:", target):
                        continue
                    resolved = (markdown.parent / target).resolve()
                    assert resolved.is_relative_to(skill.resolve()) and resolved.exists(), target


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="Destination .zip file")
    args = parser.parse_args()
    if args.output.suffix.lower() != ".zip":
        parser.error("Destination must end with .zip")
    contents = write_archive(args.output)
    validate_archive(args.output, contents)
    digest = hashlib.sha256(args.output.read_bytes()).hexdigest()
    print(f"Built and checked one plugin, {len(contents)} files: {args.output.resolve()}")
    print(f"SHA256 {digest}")


if __name__ == "__main__":
    main()
