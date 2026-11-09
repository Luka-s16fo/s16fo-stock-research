#!/usr/bin/env python3
"""Build a single-plugin compatibility ZIP for ChatGPT's New plugin uploader.

The Git checkout is a marketplace source, not an upload archive. Only the
generated Codex-format manifest and bundled skill resources enter this ZIP.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path, PurePosixPath
import re
import stat
import tempfile
import xml.etree.ElementTree as ET
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
PREFIX = "s16fo-stock-research"


def validate_manifest(metadata: dict) -> None:
    """Check required skills-only Codex upload fields and their listing types.

    Requirements: https://developers.openai.com/plugins/deploy/submission-errors
    This validates package fields, not acceptance by the live importer.
    """
    def text_field(container: dict, field: str, limit: int, *, multiline: bool = False) -> None:
        value = container.get(field)
        if not isinstance(value, str) or not value.strip() or len(value) > limit:
            raise ValueError(f"{field} must be a nonempty string of at most {limit} characters")
        if not multiline and ("\n" in value or "\r" in value):
            raise ValueError(f"{field} must fit on one line")

    text_field(metadata, "name", 64)
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", metadata["name"]):
        raise ValueError("Invalid plugin name")
    text_field(metadata, "version", 64)
    if not re.fullmatch(r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)(?:-[0-9A-Za-z.-]+)?(?:\+[0-9A-Za-z.-]+)?", metadata["version"]):
        raise ValueError("Plugin version must be semantic versioning")
    text_field(metadata, "description", 1024, multiline=True)
    author = metadata.get("author")
    if not isinstance(author, dict):
        raise ValueError("author must be an object")
    text_field(author, "name", 120)
    interface = metadata.get("interface")
    if not isinstance(interface, dict):
        raise ValueError("interface must be an object")
    for field, limit in (("displayName", 80), ("shortDescription", 240), ("developerName", 120)):
        text_field(interface, field, limit)
    text_field(interface, "longDescription", 4000, multiline=True)
    if interface.get("category", "Other") not in {
        "Productivity", "Creativity", "Developer Tools", "Business & Operations",
        "Data & Analytics", "Communication", "Education & Research", "Security",
        "Finance", "Healthcare", "Travel", "Entertainment", "Other",
    }:
        raise ValueError("Unknown interface.category")
    capabilities = interface.get("capabilities")
    if not isinstance(capabilities, list) or len(capabilities) > 20:
        raise ValueError("interface.capabilities must be a list of at most 20 strings")
    for capability in capabilities:
        text_field({"capability": capability}, "capability", 120)
    for field in ("logo", "composerIcon"):
        text_field(interface, field, 2048)
        value = interface[field]
        relative = PurePosixPath(value)
        if not value.startswith("./") or "\\" in value or relative.is_absolute() or ".." in relative.parts:
            raise ValueError(f"interface.{field} must be a ./-prefixed path inside the plugin")
    if "defaultPrompt" in interface:
        prompts = interface["defaultPrompt"]
        prompts = [prompts] if isinstance(prompts, str) else prompts
        if not isinstance(prompts, list) or len(prompts) > 3:
            raise ValueError("interface.defaultPrompt must be a string or list of at most three strings")
        for prompt in prompts:
            text_field({"defaultPrompt": prompt}, "defaultPrompt", 512)
    if metadata.get("skills") != "./skills/":
        raise ValueError("skills must refer to ./skills/")


def validate_icon(data: bytes) -> None:
    """The package uses one self-contained square SVG for both icon slots."""
    if len(data) > 5 * 1024 * 1024:
        raise ValueError("Plugin icon exceeds 5 MiB")
    root = ET.fromstring(data.decode("utf-8"))
    if root.tag != "{http://www.w3.org/2000/svg}svg":
        raise ValueError("Invalid SVG root")
    dimensions = [float(value) for value in root.attrib["viewBox"].split()]
    if len(dimensions) != 4 or not all(math.isfinite(value) for value in dimensions):
        raise ValueError("Invalid SVG viewBox")
    width, height = dimensions[2:]
    if width != height or width < 48:
        raise ValueError("Plugin icon must be square and at least 48 by 48")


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
    validate_manifest(manifest)
    contents = {
        ".codex-plugin/plugin.json": (json.dumps(manifest, indent=2) + "\n").encode("utf-8")
    }
    for field in ("logo", "composerIcon"):
        relative = interface[field].removeprefix("./")
        source = ROOT / relative
        if source.is_symlink() or not source.resolve().is_relative_to(ROOT) or source.suffix != ".svg":
            raise ValueError(f"Invalid packaged SVG asset: {relative}")
        contents[relative] = source.read_bytes()
        validate_icon(contents[relative])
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
        validate_manifest(metadata)
        for field in ("logo", "composerIcon"):
            icon = metadata["interface"][field].removeprefix("./")
            validate_icon(archive.read(f"{PREFIX}/{icon}"))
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
