"""Scan staged additions, a tracked checkout or the actual npm package for common private data."""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import tarfile
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PATTERNS = {
    "personal path": re.compile(r"(?:/Users/|/home/|[A-Za-z]:\\Users\\)[A-Za-z0-9._-]+", re.I),
    "email": re.compile(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}"),
    "UUID": re.compile(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b", re.I),
    "credential": re.compile(r"(?:\b(?:sk|ghp|github_pat|npm|xox[baprs])[-_][A-Za-z0-9_-]{16,}|\b(?:api[_-]?key|access[_-]?token|secret|password)\s*[:=]\s*['\"][A-Za-z0-9_./+\-=]{12,}['\"]|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----)", re.I),
}


def scan_line(line: str, location: str, number: int) -> list[str]:
    findings = []
    for kind, pattern in PATTERNS.items():
        matches = pattern.finditer(line)
        if kind == "email":
            matches = (m for m in matches if not (
                m.group().lower().endswith(("@example.com", "@example.org", "@example.net", "@example.invalid", "@users.noreply.github.com"))
                or m.group().lower().startswith("noreply@")))
        if next(matches, None):
            findings.append(f"{kind}: {location}, line {number}")
    return findings


def scan_staged() -> list[str]:
    diff = subprocess.run(["git", "diff", "--cached", "--no-ext-diff", "--no-color", "--no-renames", "--unified=0"],
                          cwd=ROOT, capture_output=True, check=True).stdout.decode("utf-8", "replace")
    findings = []
    file_number = 0
    line_number = 0
    in_hunk = False
    for line in diff.splitlines():
        if line.startswith("diff --git "):
            file_number += 1
            in_hunk = False
        elif line.startswith("Binary files ") or line.startswith("GIT binary patch"):
            print(f"Manual review required: binary staged file {file_number}")
        elif line.startswith("@@ "):
            match = re.search(r"\+(\d+)(?:,\d+)? @@", line)
            if not match:
                raise ValueError("invalid diff")
            line_number = int(match.group(1))
            in_hunk = True
        elif in_hunk and line.startswith("+"):
            findings.extend(scan_line(line[1:], f"staged file {file_number}", line_number))
            line_number += 1
        elif line.startswith(" "):
            line_number += 1
    return findings


def scan_tracked() -> list[str]:
    names = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True).stdout
    findings = []
    binaries = 0
    for index, raw in enumerate(names.split(b"\0"), 1):
        if not raw:
            continue
        location = f"tracked file {index}"
        name = os.fsdecode(raw)
        findings.extend(scan_line(name, f"{location} name", 1))
        path = ROOT / name
        if path.is_symlink():
            findings.extend(scan_line(os.readlink(path), location, 1))
            continue
        with path.open("rb") as stream:
            if b"\0" in stream.peek(8192)[:8192]:
                binaries += 1
                continue
            for number, line in enumerate(stream, 1):
                findings.extend(scan_line(line.decode("utf-8", "replace"), location, number))
    if binaries:
        print(f"Skipped binary contents: {binaries}. Review changed binaries manually.")
    return findings


def scan_package() -> list[str]:
    findings = []
    with tempfile.TemporaryDirectory() as directory:
        subprocess.run(["npm", "pack", "--ignore-scripts", "--pack-destination", directory],
                       cwd=ROOT, capture_output=True, check=True,
                       env={**os.environ, "npm_config_cache": str(Path(directory) / "cache")})
        archives = list(Path(directory).glob("*.tgz"))
        if len(archives) != 1:
            raise ValueError("package archive unavailable")
        with tarfile.open(archives[0], "r:gz") as archive:
            for index, member in enumerate(archive, 1):
                findings.extend(scan_line(member.name, f"package member {index} name", 1))
                if member.isfile():
                    stream = archive.extractfile(member)
                    if stream is None:
                        raise ValueError("package member unavailable")
                    for number, line in enumerate(stream.read().decode("utf-8", "replace").splitlines(), 1):
                        findings.extend(scan_line(line, f"package member {index}", number))
    return findings


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--tracked", action="store_true", help="Scan tracked names and text in this checkout")
    mode.add_argument("--package", action="store_true", help="Pack and scan the npm package")
    args = parser.parse_args()
    try:
        scan = scan_package if args.package else scan_tracked if args.tracked else scan_staged
        findings = scan()
    except (OSError, subprocess.SubprocessError, tarfile.TarError, ValueError):
        print("Privacy scan failed to complete.")
        return 1
    if findings:
        print("\n".join(findings))
        return 1
    print("Privacy scan passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
