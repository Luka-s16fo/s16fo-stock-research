"""Public skill resources shared by the release builders."""
from pathlib import Path, PurePosixPath
import stat
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
PREFIX = "s16fo-stock-research"
SKILL = ROOT / "skills" / PREFIX
INSTRUCTIONS = (
    "SKILL.md",
    "references/research-contract.md",
    "references/quick-table.md",
    "references/shared.md",
    *(f"references/roles/R{role}.md" for role in range(6)),
    "references/financial-summary.md",
    "references/financial-input.md",
)
PUBLIC_FILES = (
    *INSTRUCTIONS,
    "agents/openai.yaml",
    "assets/example-financial-summary.json",
    "assets/synthetic-financial-summary.png",
    "requirements.txt",
    "scripts/render_financial_summary.py",
    "scripts/test_render_financial_summary.py",
)


def skill_contents() -> dict[str, bytes]:
    files = {}
    for name in PUBLIC_FILES:
        path = SKILL / name
        if path.resolve() != path:
            raise ValueError(f"Expected a regular skill resource: {name}")
        files[name] = path.read_bytes()
    return files


def write_zip(output: Path, contents: dict[str, bytes]) -> None:
    """Write reproducible bytes, with one explicit, named top-level directory."""
    directories = {PREFIX}
    for relative in contents:
        for parent in PurePosixPath(PREFIX, relative).parents:
            if parent.parts:
                directories.add(parent.as_posix())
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
