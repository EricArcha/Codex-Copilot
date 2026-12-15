"""Check source and npm version metadata, product budgets and optionally the committed product files."""
from __future__ import annotations

import argparse
import ast
import json
from pathlib import Path
import re
import subprocess
import tomllib

SKILL_WORD_BUDGET = 3500
SOURCE_LINE_BUDGET = 3000
ROLE_BUDGET = 5
COMMAND_BUDGET = 6


def validate(root: Path) -> str:
    version = (root / "VERSION").read_text(encoding="utf-8").strip()
    if not re.fullmatch(r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)", version):
        raise ValueError("VERSION must contain a stable major.minor.patch version")
    metadata = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
    if metadata["project"]["version"] != version:
        raise ValueError("pyproject.toml version does not match VERSION")
    changelog = (root / "CHANGELOG.md").read_text(encoding="utf-8")
    if not re.search(r"^## \[" + re.escape(version) + r"\] - \d{4}-\d{2}-\d{2}$", changelog, re.MULTILINE):
        raise ValueError("CHANGELOG.md must have a dated entry for VERSION")
    if json.loads((root / "package.json").read_text(encoding="utf-8")).get("version") != version:
        raise ValueError("package.json version does not match VERSION")
    return version


def skill_words(root: Path) -> int:
    skill = root / "skill" / "codex-copilot"
    files = [skill / "SKILL.md", *sorted((skill / "references").glob("*.md"))]
    return sum(len(path.read_text(encoding="utf-8").split()) for path in files)


def source_lines(root: Path) -> int:
    return sum(len(path.read_text(encoding="utf-8").splitlines())
               for path in sorted((root / "src").rglob("*.py")))


def role_count(root: Path) -> int:
    return len(list((root / "agents").glob("*.toml")))


def public_commands(root: Path) -> set[str]:
    """Find literal subcommands registered on the top-level parser in cli.py."""
    tree = ast.parse((root / "src" / "codex_copilot" / "cli.py").read_text(encoding="utf-8"))
    parsers: set[str] = set()
    subparsers: set[str] = set()
    for node in ast.walk(tree):
        if not (isinstance(node, ast.Assign) and len(node.targets) == 1
                and isinstance(node.targets[0], ast.Name)
                and isinstance(node.value, ast.Call)
                and isinstance(node.value.func, ast.Attribute)):
            continue
        target = node.targets[0].id
        if node.value.func.attr == "ArgumentParser":
            parsers.add(target)
        elif (node.value.func.attr == "add_subparsers"
              and isinstance(node.value.func.value, ast.Name)
              and node.value.func.value.id in parsers):
            subparsers.add(target)
    commands: set[str] = set()
    for node in ast.walk(tree):
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                and node.func.attr == "add_parser" and isinstance(node.func.value, ast.Name)
                and node.func.value.id in subparsers and node.args
                and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str)):
            commands.add(node.args[0].value)
    commands = {name for name in commands if not name.startswith("_")}
    if not commands:
        raise ValueError("Cannot determine public CLI commands from cli.py")
    return commands


def check_budgets(root: Path) -> None:
    limits = [
        ("Skill words", skill_words(root), SKILL_WORD_BUDGET),
        ("source lines", source_lines(root), SOURCE_LINE_BUDGET),
        ("managed roles", role_count(root), ROLE_BUDGET),
        ("public commands", len(public_commands(root)), COMMAND_BUDGET),
    ]
    for name, measured, budget in limits:
        if measured > budget:
            raise ValueError(f"{name} budget exceeded: {measured} > {budget}")


def check_product_tree(root: Path) -> None:
    """Product sources must be committed; never print potentially private paths."""
    try:
        result = subprocess.run(
            ["git", "status", "--porcelain=v1", "--untracked-files=all", "--",
             "src", "skill", "agents", "bin", "npm", "package.json", "VERSION"],
            cwd=root, capture_output=True, text=True, check=True, timeout=10,
        )
        ignored = subprocess.run(
            ["git", "ls-files", "--others", "--ignored", "--exclude-standard", "-z", "--",
             "src", "skill", "agents", "bin", "npm", "package.json", "VERSION"],
            cwd=root, capture_output=True, text=True, check=True, timeout=10,
        )
    except (OSError, subprocess.SubprocessError):
        raise ValueError("Cannot verify committed product trees") from None
    if any(path and not path.endswith((".pyc", ".pyo"))
           for path in ignored.stdout.split("\0")):
        raise ValueError("Product trees contain ignored non-runtime content")
    if result.stdout.strip():
        raise ValueError("Product trees contain uncommitted or untracked content")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--committed", action="store_true", help="Require clean product trees after committing")
    args = parser.parse_args()
    try:
        root = Path(__file__).resolve().parents[1]
        version = validate(root)
        check_budgets(root)
        if args.committed:
            check_product_tree(root)
    except (OSError, ValueError, KeyError, SyntaxError) as exc:
        parser.exit(1, f"Source validation failed: {exc}\n")
    print(f"Source checks passed: {version}")


if __name__ == "__main__":
    main()
