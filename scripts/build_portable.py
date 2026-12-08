#!/usr/bin/env python3
"""Build a standalone Agent Skills ZIP and a single Markdown file for chat."""
from __future__ import annotations

import argparse
import json
from pathlib import Path, PurePosixPath
import posixpath
import re
from urllib.parse import urlsplit
from zipfile import ZipFile

from skill_package import INSTRUCTIONS, PREFIX, ROOT, skill_contents, write_zip

SECTION = {name: f"s16fo-{PurePosixPath(name).stem.lower()}" for name in INSTRUCTIONS}
LINK = re.compile(r"(\[[^]\n]+\])\(([^\s()]+)\)")
CHAT_GUIDANCE = (
    "This file includes the workflow, research contract and all six role assignments. "
    "Follow links to the relevant sections below. Commands for rendering a financial "
    "summary apply when the separate skill package is available in a Python environment."
)


def markdown_bundle(files: dict[str, bytes], repository: str) -> str:
    sections = []
    for name in INSTRUCTIONS:
        body = files[name].decode("utf-8").replace("\r\n", "\n").strip()
        if name == "SKILL.md":
            frontmatter = re.match(r"\A---\n.*?\n---\n+", body, re.DOTALL)
            if not frontmatter:
                raise ValueError("Missing skill frontmatter")
            title, remaining = body[frontmatter.end():].split("\n", 1)
            body = f"{title}\n\n{CHAT_GUIDANCE}\n{remaining}"

        def rewrite_link(match: re.Match) -> str:
            label, target = match.groups()
            url = urlsplit(target)
            if url.scheme or url.netloc or not url.path:
                return match.group()
            path = posixpath.normpath(posixpath.join(posixpath.dirname(name), url.path))
            if path not in files:
                raise ValueError(f"Missing public resource linked from {name}: {target}")
            if path in SECTION:
                return f"{label}(#{url.fragment or SECTION[path]})"
            return f"{label}({repository}/blob/main/skills/{PREFIX}/{path})"

        body = LINK.sub(rewrite_link, body)
        sections.append(f'<a id="{SECTION[name]}"></a>\n\n{body}')
    return "\n\n---\n\n".join(sections) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="Output directory")
    args = parser.parse_args()
    files = skill_contents()
    repository = json.loads((ROOT / "plugin.json").read_text(encoding="utf-8"))["repository"]
    markdown = markdown_bundle(files, repository)
    zip_path = args.directory / f"{PREFIX}-skill.zip"
    write_zip(zip_path, files)
    with ZipFile(zip_path) as archive:
        entries = [entry.filename for entry in archive.infolist() if not entry.is_dir()]
        if sorted(entries) != sorted(f"{PREFIX}/{name}" for name in files):
            raise ValueError("Unexpected standalone skill ZIP contents")
        for name, data in files.items():
            if archive.read(f"{PREFIX}/{name}") != data:
                raise ValueError(f"Standalone skill ZIP differs from its source: {name}")
    md_path = args.directory / f"{PREFIX}.md"
    md_path.write_bytes(markdown.encode("utf-8"))
    print(f"Built {zip_path} ({len(files)} resources) and {md_path} ({len(INSTRUCTIONS)} sections).")


if __name__ == "__main__":
    main()
