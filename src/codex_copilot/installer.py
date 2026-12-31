from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import time
import tomllib
import uuid
from contextlib import ExitStack
from pathlib import Path
from typing import Any

from . import VERSION
from .paths import SKILL_NAMES, bin_dir, codex_home, repo_root, share_dir, skill_locations, skills_home, state_dir
from . import model_policy
from .known_skills import KNOWN_DISTRIBUTION_DIGESTS, KNOWN_SKILL_DIGESTS
from . import user_path


AGENT_FILES = tuple(role.replace("_", "-") + ".toml" for role in (*model_policy.FIXED_ROLES, model_policy.WORKER))
SYMLINK_RISK_WARNING = (
    "WARNING: Codex may reject symlinked custom-agent configuration files and report "
    "'agent type is currently not available'. Use regular copies when reliability matters: "
    "codex-copilot install --mode copy"
)
RESTART_NOTICE = "Reload Codex Desktop before using the updated custom agents in a new chat."
IMPLICIT_INVOCATION_RELOAD_NOTICE = "Reload Codex Desktop to use the updated Skill invocation preference."
IMPLICIT_INVOCATION_NOTICE = (
    "Explicit invocation is $codex-copilot. Shortcuts are $codex-copilot-plan and $codex-copilot-handoff. "
    "Only the main Skill can be invoked automatically. On first use Copilot checks for local project handoffs. "
    "New copy installations default to automatic invocation; "
    "upgrades preserve the recorded choice. Only tasks that need orchestration read quota or create run state. Change it with "
    "'codex-copilot install --implicit-invocation on|off'. Check it with 'codex-copilot doctor --json'."
)
LEGACY_IMPLICIT_INVOCATION_NOTICE = (
    "The previous release allowed implicit invocation; this upgrade turns it off unless "
    "--implicit-invocation on is given."
)
IGNORED_FINGERPRINT_FILENAMES = {".DS_Store"}


class InstallError(RuntimeError):
    pass


def manifest_path() -> Path:
    return state_dir() / "install.json"


def load_manifest() -> dict[str, Any] | None:
    path = manifest_path()
    if not path.exists():
        return None
    return _parse_manifest(path.read_text(encoding="utf-8"))


def _parse_manifest(text: str) -> dict[str, Any]:
    manifest = json.loads(text)
    if not isinstance(manifest, dict) or manifest.get("schema") not in (1, 2):
        raise InstallError("Invalid installation manifest; preserve the state directory for recovery")
    valid = isinstance(manifest.get("config_path"), str) and bool(manifest["config_path"])
    valid = valid and isinstance(manifest.get("version"), str) and isinstance(manifest.get("mode"), str) and manifest["mode"] in {"copy", "symlink"}
    valid = valid and isinstance(manifest.get("artifacts"), list) and isinstance(manifest.get("config_changes"), list)
    if "implicit_invocation" in manifest:
        value = manifest["implicit_invocation"]
        valid = valid and isinstance(value, str) and value in {"on", "off"}
    if valid:
        valid = all(isinstance(a, dict) and isinstance(a.get("target"), str) and bool(a["target"])
                    and isinstance(a.get("fingerprint"), str) and isinstance(a.get("kind"), str)
                    and ("content_fingerprint" not in a or isinstance(a["content_fingerprint"], str))
                    and (not a.get("previous_backup") or isinstance(a["previous_backup"], str)) for a in manifest["artifacts"])
        retired = manifest.get("retired_config_changes", [])
        valid = valid and isinstance(retired, list)
        valid = valid and all(isinstance(c, dict) and isinstance(c.get("path"), str)
                              and isinstance(c.get("previous_present"), bool) and "previous_value" in c and "installed_value" in c
                              for c in [*manifest["config_changes"], *retired])
    path = manifest.get("user_path")
    if path is not None:
        valid = valid and isinstance(path, dict) and isinstance(path.get("entry"), str) and isinstance(path.get("added"), bool)
    if not valid:
        raise InstallError("Invalid installation manifest fields; preserve the state directory for recovery")
    return manifest


# Only historical keys. These values never participate in installation policy.
_LEGACY_WRITES = {
    "agents.max_concurrent_threads_per_session": (3,),
    "agents.default_subagent_model": ("gpt-5.6-luna", "gpt-6-luna"),
    "agents.default_subagent_reasoning_effort": ("low", "high"),
    "features.fast_mode": (False,),
}


def _read_local(folder, *parts):
    """Read a bounded regular file, anchoring each component at its parent."""
    with ExitStack() as stack:
        parent = None
        for directory in (folder, *parts[:-1]):
            parent = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=parent)
            stack.callback(os.close, parent)
        fd = os.open(parts[-1], os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW, dir_fd=parent)
        with os.fdopen(fd, "rb") as stream:
            info = os.fstat(fd)
            if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
                raise ValueError("unexpected file")
            data = stream.read(1024 * 1024 + 1)
            if len(data) > 1024 * 1024:
                raise ValueError("oversized file")
            return data.decode("utf-8")


def _legacy_changes(current):
    # 2.9–3.0.1 cleared the active list. Follow only our own numbered
    # install.json backups, never a config backup or an arbitrary path.
    for _ in range(8):
        if current["config_path"] != str(codex_home() / "config.toml"):
            raise ValueError("different configuration")
        changes = current["config_changes"] + current.get("retired_config_changes", [])
        if changes:
            return changes
        folder = Path(current["backup_dir"])
        if folder.parent != state_dir() / "backups" or not re.fullmatch("[0-9a-f]{32}", folder.name):
            raise ValueError("invalid transaction")
        location = (state_dir(), "backups", folder.name)
        recovery = json.loads(_read_local(*location, "recovery.json"))
        previous = recovery[str(manifest_path())]
        if previous is None:
            return []
        path = Path(previous)
        if path.parent != folder or not re.fullmatch("[0-9]+", path.name):
            raise ValueError("invalid backup")
        current = _parse_manifest(_read_local(*location, path.name))
    raise ValueError("history limit")


def migration_notice(current):
    """Advice only. Never display arbitrary strings from TOML or old manifests."""
    if not current or os.name == "nt":
        return None
    try:
        changes = _legacy_changes(current)
        if not changes:
            return None
        try:
            config = tomllib.loads(_read_local(codex_home(), "config.toml"))
        except FileNotFoundError:
            return None
        hints = []
        for key, writes in _LEGACY_WRITES.items():
            records = [row for row in changes if row["path"] == key]
            if len(records) != 1:
                continue
            item = records[0]
            section, name = key.split(".")
            table = config.get(section)
            value = table.get(name) if isinstance(table, dict) else None
            old, installed = item["previous_value"], item["installed_value"]
            kind = type(writes[0])
            if (type(value) is not kind or type(installed) is not kind
                    or installed not in writes or value != installed):
                continue
            if item["previous_present"] != (old is not None):
                continue
            if not item["previous_present"]:
                hint = "previously unset (remove this key to use the default)"
            elif type(old) is not kind:
                raise ValueError("unexpected old value")
            elif old == installed:
                continue
            elif kind is str:
                hint = "previously set to a different value"
            else:
                hint = f"previously {str(old).lower()}"
            hints.append(f"  {key}: {hint}")
        if hints:
            return ("Some settings still match values written by older Codex-Copilot versions. "
                    "Keep them or manually restore your preferences in config.toml. "
                    "Copilot leaves this file unchanged.\n" + "\n".join(hints))
    except (OSError, ValueError, TypeError, KeyError, RecursionError, InstallError):
        return ("Could not verify settings history. If you used Copilot before 2.9, "
                "review your Codex preferences. Copilot leaves config.toml unchanged.")
    return None


def _protect_config(manifest, targets=()) -> None:
    """Neither an old artifact record nor an override can claim the global config."""
    def locations(path):
        # Protect both a symlink entry and its destination on case-insensitive volumes.
        return {Path(str(p).casefold()) for p in (path.parent.resolve() / path.name, os.path.realpath(path))}

    protected = locations(codex_home() / "config.toml")
    paths = {manifest_path(), state_dir() / "backups", *targets}
    if manifest:
        protected.update(locations(Path(manifest["config_path"])))
        paths.update(Path(item["target"]) for item in manifest["artifacts"])
    for path in paths:
        if any(p.is_relative_to(c) or c.is_relative_to(p) for p in locations(path) for c in protected):
            raise InstallError(f"Installation target overlaps Codex config.toml: {path}")


def _atomic_write(path: Path, content: str, mode: int | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.{uuid.uuid4().hex}.tmp")
    temporary.write_text(content, encoding="utf-8")
    if mode is not None and os.name != "nt":
        temporary.chmod(mode)
    elif path.exists() and os.name != "nt":
        temporary.chmod(stat.S_IMODE(path.stat().st_mode))
    try:
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def artifact_fingerprint(path: Path) -> str:
    digest = hashlib.sha256()
    if path.is_symlink():
        digest.update(f"link:{os.readlink(path)}".encode())
        return digest.hexdigest()
    if path.is_file():
        digest.update(path.read_bytes())
        return digest.hexdigest()
    if path.is_dir():
        for child in _fingerprint_files(path):
            digest.update(str(child.relative_to(path)).encode())
            digest.update(child.read_bytes())
        return digest.hexdigest()
    return "missing"


def source_identity(root: Path) -> dict[str, Any]:
    """Compare product bytes with Git blobs without running workspace filters or hooks."""
    unknown = {"source_revision": None, "source_state": "unknown"}
    if not (root / ".git").exists():
        return unknown

    def read(*args):
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        return subprocess.run(["git", "--no-replace-objects", *args], cwd=root, env=env, check=True,
                              capture_output=True, timeout=5).stdout

    try:
        head = read("rev-parse", "--verify", "HEAD").strip().decode("ascii")
        paths = ("src", "skill", "agents", "bin", "VERSION")
        tree = read("ls-tree", "-rz", head, "--", *paths)
        expected = {}
        for line in tree.split(b"\0"):
            if line:
                metadata, name = line.split(b"\t", 1)
                mode, kind, digest = metadata.split()
                if kind != b"blob" or mode not in {b"100644", b"100755"}:
                    return unknown
                expected[name.decode("utf-8")] = digest.decode("ascii")
        actual = {}
        for name in paths:
            folder = root / name
            for item in ([folder] if folder.is_file() else _fingerprint_files(folder)):
                if item.is_symlink() or not item.resolve().is_relative_to(root.resolve()):
                    return unknown
                content = item.read_bytes()
                # .gitattributes explicitly checks out this launcher with CRLF.
                if item == root / "bin/codex-copilot.cmd":
                    content = content.replace(b"\r\n", b"\n")
                algorithm = "sha256" if len(head) == 64 else "sha1"
                actual[item.relative_to(root).as_posix()] = hashlib.new(
                    algorithm, f"blob {len(content)}\0".encode() + content).hexdigest()
        if not expected or expected != actual:
            return {"source_revision": None, "source_state": "modified"}
        return {"source_revision": head, "source_state": "clean"}
    except (OSError, ValueError, subprocess.SubprocessError):
        return unknown


def _distribution_fingerprint(root: Path) -> str:
    digest = hashlib.sha256()
    for name in ("src", "skill", "agents", "bin", "VERSION"):
        path = root / name
        if path.is_file():
            digest.update(name.encode())
            digest.update(path.read_bytes())
            continue
        for child in _fingerprint_files(path):
            digest.update(str(child.relative_to(root)).encode())
            digest.update(child.read_bytes())
    return digest.hexdigest()


def _fingerprint_files(root: Path, *, include_cache: bool = False) -> list[Path]:
    return sorted(
        item
        for item in root.rglob("*")
        if item.is_file() and item.name not in IGNORED_FINGERPRINT_FILENAMES
        and (include_cache or item.suffix not in {".pyc", ".pyo"})
    )


def artifact_fingerprint_for(item: dict[str, Any]) -> str:
    """Fingerprint an installed artifact using the algorithm recorded for its kind."""
    target = Path(item["target"])
    if item.get("kind") == "distribution":
        return _distribution_fingerprint(target)
    return artifact_fingerprint(target)


def artifact_matches(item: dict[str, Any]) -> bool:
    target = Path(item["target"])
    if item.get("kind") == "agent" and target.is_symlink():
        # Link identity alone cannot prove the instructions behind it are unchanged.
        if not item.get("content_fingerprint") or not target.is_file():
            return False
        if hashlib.sha256(target.read_bytes()).hexdigest() != item["content_fingerprint"]:
            return False
    if item.get("kind") == "distribution":
        target = Path(item["target"])
        if target.exists() and any(p.name not in {"src", "skill", "agents", "bin", "VERSION", ".DS_Store"} for p in target.iterdir()):
            return False
    if artifact_fingerprint_for(item) == item.get("fingerprint"):
        return True
    if item.get("kind") == "distribution" and item.get("fingerprint_schema", 1) == 1:
        target = Path(item["target"])
        # v0.1.0 copied/fingerprinted bytecode. Verify its actual algorithm first;
        # a known release digest also permits regenerated caches to migrate safely.
        legacy = hashlib.sha256()
        portable = hashlib.sha256()
        for name in ("src", "skill", "agents", "bin", "VERSION"):
            path = target / name
            if path.is_file():
                legacy.update(name.encode())
                legacy.update(path.read_bytes())
            else:
                for child in _fingerprint_files(path, include_cache=True):
                    legacy.update(str(child.relative_to(target)).encode())
                    legacy.update(child.read_bytes())
        for child in sorted(p for name in ("src", "skill", "agents", "bin", "VERSION") for p in ([target / name] if (target / name).is_file() else _fingerprint_files(target / name))):
            portable.update(child.relative_to(target).as_posix().encode())
            portable.update(child.read_bytes().replace(b"\r\n", b"\n"))
        return legacy.hexdigest() == item.get("fingerprint") or portable.hexdigest() in KNOWN_DISTRIBUTION_DIGESTS
    return False


def _skill_digest(root: Path) -> str:
    digest = hashlib.sha256()
    for child in _fingerprint_files(root):
        digest.update(child.relative_to(root).as_posix().encode())
        digest.update(child.read_bytes().replace(b"\r\n", b"\n"))
    return digest.hexdigest()


def _launcher_names() -> tuple[str, ...]:
    return ("codex-copilot", "codex-copilot.py", "codex-copilot.cmd") if os.name == "nt" else ("codex-copilot",)


def _planned() -> list[tuple[Path, Path, str]]:
    root = repo_root()
    return [
        *[(root / "skill" / name, skills_home() / name,
           "skill" if name == "codex-copilot" else "skill_entry") for name in SKILL_NAMES],
        *[(root / "agents" / name, codex_home() / "agents" / name, "agent") for name in AGENT_FILES],
        *[(root / "bin" / name, bin_dir() / name, "executable") for name in _launcher_names()],
    ]


def expected_artifact_targets(mode: str) -> set[str]:
    targets = {str(target) for _, target, _ in _planned()} | {str(bin_dir() / "codex-copilot.runtime.json")}
    if mode == "copy":
        targets.add(str(share_dir()))
    return targets


def _legacy_agent_matches(item: dict[str, Any], source: Path | None) -> bool:
    """Upgrade old link-only records only when content matches the reviewed source."""
    target = Path(item["target"])
    return (item.get("kind") == "agent" and "content_fingerprint" not in item
            and target.is_symlink() and source is not None and source.is_file()
            and target.is_file() and artifact_fingerprint(target) == item["fingerprint"]
            and target.read_bytes() == source.read_bytes())


def launcher_ready(path: Path) -> bool:
    return path.is_file() and (os.name == "nt" or os.access(path, os.X_OK))


def _is_current_install(manifest: dict[str, Any] | None, mode: str, implicit_invocation: str = "off") -> bool:
    if not manifest or manifest.get("status") == "uninstall-residue" or manifest.get("mode") != mode or manifest.get("version") != VERSION:
        return False
    if manifest.get("implicit_invocation") != implicit_invocation:
        return False
    artifacts = manifest.get("artifacts", [])
    if not artifacts or any(not artifact_matches(item) for item in artifacts):
        return False
    targets = {item.get("target") for item in artifacts}
    expected = expected_artifact_targets(mode)
    if not expected.issubset(targets) or not launcher_ready(bin_dir() / _launcher_names()[0]):
        return False
    if mode == "copy":
        distribution = next((item for item in artifacts if item.get("kind") == "distribution"), None)
        if not distribution or str(share_dir()) != distribution["target"]:
            return False
        if _distribution_fingerprint(repo_root()) != distribution.get("fingerprint"):
            return False
    return True


def _agent_file_will_change(source: Path, target: Path, mode: str) -> bool:
    if not target.is_file() or target.is_symlink() != (mode == "symlink"):
        return True
    if mode == "symlink" and target.resolve() != source.resolve():
        return True
    return target.read_bytes() != source.read_bytes()


def _remove(path: Path) -> None:
    if path.is_symlink() or path.is_file():
        path.unlink(missing_ok=True)
    elif path.is_dir():
        shutil.rmtree(path)


def _copy(source: Path, target: Path) -> None:
    if source.is_symlink():
        target.symlink_to(os.readlink(source), target_is_directory=source.is_dir())
    elif source.is_dir():
        shutil.copytree(source, target, symlinks=True, ignore=shutil.ignore_patterns("*.pyc", "*.pyo"))
    else:
        shutil.copy2(source, target)


def _artifact_state(path: Path):
    """Identify exact replacements, including empty directories and cache files."""
    try:
        info = path.lstat()
    except FileNotFoundError:
        return None
    if stat.S_ISDIR(info.st_mode):
        content = {p.name: _artifact_state(p) for p in path.iterdir()}
    elif stat.S_ISREG(info.st_mode):
        content = hashlib.sha256(path.read_bytes()).digest()
    else:
        content = os.readlink(path) if stat.S_ISLNK(info.st_mode) else None
    return info.st_dev, info.st_ino, info.st_mode, content


class _Transaction:
    """Keep recoverable originals and stage replacements on each target filesystem."""
    def __init__(self, checked=None) -> None:
        self.checked = checked if checked is not None else {}
        self.root = state_dir() / "backups" / uuid.uuid4().hex
        self.root.mkdir(parents=True)
        self.originals: dict[Path, Path | None] = {}
        self.parents: list[Path] = []
        self.staged: list[Path] = []
        self.expected_text: dict[Path, str] = {}
        self.replaced: dict[Path, tuple | None] = {}

    def backup(self, target: Path) -> Path | None:
        if target in self.originals:
            return self.originals[target]
        if target not in self.checked:
            self.checked[target] = _artifact_state(target)
        previous = None
        if target.exists() or target.is_symlink():
            previous = self.root / str(len(self.originals))
            _copy(target, previous)
        self.originals[target] = previous
        _atomic_write(self.root / "recovery.json", json.dumps({str(k): str(v) if v else None for k, v in self.originals.items()}, indent=2))
        return previous

    def parent(self, target: Path) -> None:
        missing = []
        parent = target.parent
        while not parent.exists():
            missing.append(parent)
            parent = parent.parent
        target.parent.mkdir(parents=True, exist_ok=True)
        self.parents.extend(reversed(missing))

    def replace(self, source: Path, target: Path, mode: str = "copy") -> Path | None:
        previous = self.backup(target)
        self.parent(target)
        staged = target.with_name(f".{target.name}.{uuid.uuid4().hex}.stage")
        self.staged.append(staged)
        if mode == "symlink":
            staged.symlink_to(source.resolve(), target_is_directory=source.is_dir())
        elif mode == "distribution":
            staged.mkdir()
            for name in ("src", "skill", "agents", "bin", "VERSION"):
                _copy(source / name, staged / name)
        else:
            _copy(source, staged)
            if mode == "implicit":
                policy_path = staged / "agents" / "openai.yaml"
                policy_text = policy_path.read_text(encoding="utf-8")
                policy_line = "  allow_implicit_invocation: false"
                lines = policy_text.splitlines(keepends=True)
                if sum(line.rstrip("\r\n") == policy_line for line in lines) != 1:
                    raise InstallError("Installed Skill policy must contain exactly one default implicit invocation line")
                _atomic_write(policy_path, "".join(
                    "  allow_implicit_invocation: true" + line[len(policy_line):]
                    if line.rstrip("\r\n") == policy_line else line for line in lines))
            elif mode == "executable":
                if not stat.S_ISREG(staged.lstat().st_mode):
                    raise InstallError("Copy installation requires a regular launcher")
                staged.chmod(staged.stat().st_mode | 0o111, follow_symlinks=False)
        expected = _artifact_state(staged)
        self._clear(target)
        os.replace(staged, target)
        self.staged.pop()
        self.replaced[target] = expected
        return previous

    def text(self, target: Path, content: str, mode: int | None = None) -> None:
        self.backup(target)
        self.parent(target)
        self._check(target)
        self.expected_text[target] = content
        _atomic_write(target, content, mode)

    def remove(self, target: Path) -> None:
        self.backup(target)
        self._clear(target)

    def _check(self, target: Path) -> None:
        if _artifact_state(target) != self.checked[target]:
            raise InstallError(f"Artifact changed since preflight: {target}")

    def _clear(self, target: Path) -> None:
        self._check(target)
        self.replaced[target] = None
        _remove(target)

    def rollback(self) -> None:
        failures = []
        for target, previous in reversed(list(self.originals.items())):
            try:
                if target in self.replaced:
                    if _artifact_state(target) != self.replaced[target]:
                        failures.append(str(target))
                        continue
                elif target in self.expected_text:
                    current = target.read_text(encoding="utf-8") if target.is_file() and not target.is_symlink() else None
                    if current != self.expected_text[target]:
                        if previous and previous.is_file() and current == previous.read_text(encoding="utf-8"):
                            continue
                        failures.append(str(target))
                        continue
                else:
                    continue  # Backed up but never written.
                _remove(target)
                if previous:
                    target.parent.mkdir(parents=True, exist_ok=True)
                    _copy(previous, target)
            except (OSError, UnicodeError):
                failures.append(str(target))
        for staged in self.staged:
            try:
                _remove(staged)
            except OSError:
                failures.append(str(staged))
        for parent in reversed(self.parents):
            try:
                parent.rmdir()
            except OSError:
                pass
        if failures:
            raise InstallError(f"Rollback incomplete; preserve {self.root} and recover: {', '.join(failures)}")


def _rollback(transaction: _Transaction, path_written: bool, before, after) -> None:
    failures = []
    if path_written:
        try:
            if user_path.read() == after:
                user_path.write(before)
            else:
                failures.append("user PATH changed concurrently; preserved current value")
        except Exception as exc:
            failures.append(f"user PATH restoration: {exc}")
    try:
        transaction.rollback()
    except Exception as exc:
        failures.append(str(exc))
    if failures:
        raise InstallError(f"Rollback incomplete; preserve {transaction.root}. " + "; ".join(failures))


def _preflight(target: Path, source: Path | None, kind: str, managed: dict[str, dict[str, Any]]) -> bool:
    if not target.exists() and not target.is_symlink():
        return False
    item = managed.get(str(target))
    if item:
        if not artifact_matches(item) and not _legacy_agent_matches(item, source):
            raise InstallError(f"Refusing to overwrite modified managed path: {target}. Back up and resolve the conflict first.")
        return False
    if kind in {"skill", "skill_entry"} and source and target.is_dir():
        digest = _skill_digest(target)
        if (kind == "skill" and digest in KNOWN_SKILL_DIGESTS) or digest == _skill_digest(source):
            return True
    if source and target.is_symlink() and target.resolve() == source.resolve():
        return True
    raise InstallError(f"Refusing to overwrite unmanaged path: {target}")


def _plan_token(current: dict[str, Any] | None, planned: list[tuple[Path | None, Path, str]], actions: list[str], path_before: dict[str, Any] | None) -> str:
    digest = hashlib.sha256()
    digest.update(json.dumps([current, actions, path_before], sort_keys=True).encode())
    for source, target, kind in planned:
        if source:
            fingerprint = _distribution_fingerprint(source) if kind == "distribution" else artifact_fingerprint(source)
            digest.update(f"{kind}:{source}:{fingerprint}".encode())
        digest.update(f"{kind}:{target}:{artifact_fingerprint(target)}".encode())
    return digest.hexdigest()


def _switch_implicit_invocation(current: dict[str, Any], desired: str, result: dict[str, Any]) -> dict[str, Any]:
    skill = next(item for item in current["artifacts"] if item["kind"] == "skill")
    policy = Path(skill["target"]) / "agents" / "openai.yaml"
    with policy.open(encoding="utf-8", newline="") as stream:
        lines = stream.read().splitlines(keepends=True)
    old = "  allow_implicit_invocation: " + ("true" if current["implicit_invocation"] == "on" else "false")
    new = "  allow_implicit_invocation: " + ("true" if desired == "on" else "false")
    if (sum(line.rstrip("\r\n") == old for line in lines) != 1
            or sum(line.lstrip().startswith("allow_implicit_invocation:") for line in lines) != 1):
        raise InstallError("Installed Skill policy must contain exactly one recorded implicit invocation line")
    updated_policy = "".join(new + line[len(old):] if line.rstrip("\r\n") == old else line for line in lines)
    transaction = _Transaction()
    try:
        transaction.text(policy, updated_policy, stat.S_IMODE(policy.stat().st_mode))
        artifacts = [dict(item) for item in current["artifacts"]]
        for item in artifacts:
            if item["kind"] == "skill":
                item["fingerprint"] = artifact_fingerprint(Path(item["target"]))
        manifest = {**current, "implicit_invocation": desired, "artifacts": artifacts}
        transaction.text(manifest_path(), json.dumps(manifest, indent=2, sort_keys=True) + "\n", 0o600)
    except Exception as exc:
        _rollback(transaction, False, None, None)
        raise InstallError(f"Installation failed and was rolled back: {exc}. Backups: {transaction.root}") from exc
    return {**result, "changed": True, "needs_confirmation": False, "manifest": str(manifest_path())}


def install(*, mode: str = "copy", dry_run: bool = False, expected_plan_token: str | None = None, add_to_path: bool = False,
            implicit_invocation: str | None = None) -> dict[str, Any]:
    if mode not in {"copy", "symlink"}:
        raise InstallError(f"Unsupported install mode: {mode}")
    if add_to_path and os.name != "nt":
        raise InstallError("--add-to-path manages Windows user PATH only; configure your shell PATH on macOS/Linux")
    current = load_manifest()
    if implicit_invocation is None:
        implicit_invocation = (current.get("implicit_invocation", "off") if current else
                               "on" if mode == "copy" else "off")
    if not isinstance(implicit_invocation, str) or implicit_invocation not in {"on", "off"}:
        raise InstallError("Implicit invocation must be on or off")
    if mode == "symlink" and implicit_invocation == "on":
        raise InstallError("Symlink installs use the repository default (off); copy mode is required to enable implicit invocation")
    if current and current.get("status") == "uninstall-residue":
        raise InstallError("Previous uninstall preserved modified files. Resolve them and run uninstall again before installing.")
    planned = _planned()
    config_path = codex_home() / "config.toml"
    if current and Path(current["config_path"]).parent.resolve() != config_path.parent.resolve():
        raise InstallError("Uninstall before changing CODEX_HOME for an existing managed installation")
    old_skill = next((a for a in (current or {}).get("artifacts", []) if a["kind"] == "skill"), None)
    if old_skill and Path(old_skill["target"]).absolute() != (skills_home() / "codex-copilot").absolute():
        raise InstallError("Uninstall and resolve the existing Skill registration before changing SKILLS_HOME")
    previous_path = (current or {}).get("user_path")
    if previous_path and previous_path.get("added") and user_path.normalize(previous_path["entry"]) != user_path.normalize(str(bin_dir().resolve())):
        raise InstallError("Uninstall before changing BIN_DIR for a PATH-managed installation; this preserves PATH ownership")
    setting_only = (mode == "copy" and not add_to_path and current is not None
                    and current.get("implicit_invocation") in {"on", "off"}
                    and current["implicit_invocation"] != implicit_invocation
                    and _is_current_install(current, mode, current["implicit_invocation"])
                    and {item["target"] for item in current["artifacts"]} == expected_artifact_targets(mode))
    current_install = _is_current_install(current, mode, implicit_invocation)
    if mode == "copy" and not current_install and not setting_only:
        root, destination = repo_root().resolve(), share_dir().resolve()
        if root == destination or root.is_relative_to(destination) or destination.is_relative_to(root):
            raise InstallError("Copy-mode upgrades must run from a source checkout outside the installed copy")
    managed = {item["target"]: item for item in (current or {}).get("artifacts", [])}
    duplicates = [p for name in SKILL_NAMES for p in skill_locations(name)
                  if p != skills_home() / name and (p.exists() or p.is_symlink())]
    if duplicates:
        raise InstallError("Duplicate Skill registrations detected; back up and resolve them first: " + ", ".join(map(str, duplicates)))
    pointer = bin_dir() / "codex-copilot.runtime.json"
    preflight = [*planned, (None, pointer, "runtime")]
    if mode == "copy":
        preflight.append((repo_root(), share_dir(), "distribution"))
    # Ensure a copied distribution cannot swallow another managed/user location.
    targets = [target.absolute() for _, target, _ in preflight]
    _protect_config(current, targets)
    for index, target in enumerate(targets):
        if any(target == other or target.is_relative_to(other) or other.is_relative_to(target) for other in targets[index + 1:]):
            raise InstallError("Installation target directories overlap; choose separate skill, runtime, bin and state directories")
        if state_dir().absolute() == target or state_dir().absolute().is_relative_to(target):
            raise InstallError("State directory must be outside managed artifacts")
    checked = {} if dry_run else {path: _artifact_state(path) for path in set(targets).union(map(Path, managed))}
    adopted = {str(target) for source, target, kind in preflight if _preflight(target, source, kind, managed)}
    planned_targets = {str(target) for _, target, _ in preflight}
    preserved = []
    for item in (current or {}).get("artifacts", []):
        target = Path(item["target"])
        source = next((s for s, t, _ in planned if t == target), None)
        if (target.exists() or target.is_symlink()) and not artifact_matches(item) and not _legacy_agent_matches(item, source):
            if item["target"] not in planned_targets and item.get("kind") == "agent":
                # Retired roles belong to the user once edited; leave them in place.
                preserved.append(item)
                continue
            raise InstallError(f"Refusing upgrade with modified managed path: {target}")
    path_before = path_after = ownership = None
    if add_to_path:
        path_before, path_after, ownership = user_path.plan(bin_dir())
    actions = [f"{mode}: {source} -> {target}" for source, target, _ in planned]
    if os.name != "nt":
        launcher = bin_dir() / "codex-copilot"
        if mode == "copy" and (repo_root() / "bin" / launcher.name).is_symlink():
            raise InstallError("Copy installation requires a regular launcher")
        if launcher.is_file() and not launcher_ready(launcher):
            actions.append(f"restore executable launcher: {launcher}")
        if mode == "symlink" and not launcher_ready(repo_root() / "bin" / launcher.name):
            raise InstallError("Source launcher is not executable; repair the source before linking")
    actions.append(f"write runtime location: {pointer}")
    actions.append(f"set implicit invocation: {implicit_invocation}")
    if mode == "copy":
        actions.insert(0, f"copy distribution: {repo_root()} -> {share_dir()}")
    actions.extend(f"back up and adopt verified Skill: {target}" for target in sorted(adopted))
    stale = [item for item in (current or {}).get("artifacts", [])
             if item["target"] not in planned_targets and item not in preserved]
    actions.extend(f"remove obsolete copied distribution: {item['target']}" if item["kind"] == "distribution" else f"remove obsolete artifact: {item['target']}" for item in stale)
    if ownership and ownership["added"]:
        actions.append(f"append Windows user PATH: {ownership['entry']}")
    if setting_only:
        actions = [f"set implicit invocation: {implicit_invocation}"]
    warnings = [IMPLICIT_INVOCATION_NOTICE]
    if current and current["version"] != VERSION and (notice := migration_notice(current)):
        warnings.append(notice)
        warnings.append("After upgrading, paste this into a new Codex chat. Review options first. "
                        "Changes require separate confirmation.\n$codex-copilot 检查并恢复旧版遗留设置")
    warnings.extend(f"Preserved user-modified retired role: {item['target']}" for item in preserved)
    if current and "implicit_invocation" not in current:
        warnings.append(LEGACY_IMPLICIT_INVOCATION_NOTICE)
    if mode == "symlink":
        warnings.insert(0, SYMLINK_RISK_WARNING)
    if os.name == "nt":
        warnings.append(f"Launcher: {bin_dir() / 'codex-copilot.cmd'}. Open a new terminal after persistent PATH changes; default installation does not change PATH.")
    token = _plan_token(current, preflight, actions, path_before)
    if expected_plan_token is not None and expected_plan_token != token:
        raise InstallError("Installation plan changed; run 'codex-copilot install --dry-run' and review it again")
    no_changes = current_install and not (ownership and ownership["added"])
    result = {"changed": False, "dry_run": dry_run, "actions": ["Already installed; no changes."] if no_changes else actions,
              "warnings": warnings, "needs_confirmation": not no_changes, "config_changes": [], "plan_token": token}
    if dry_run or no_changes:
        return result
    previous_implicit = current.get("implicit_invocation", "on") if current else "off"
    installed_policy = skills_home() / "codex-copilot" / "agents" / "openai.yaml"
    if previous_implicit != implicit_invocation or (implicit_invocation == "on" and not installed_policy.is_file()):
        warnings.append(IMPLICIT_INVOCATION_RELOAD_NOTICE)
    if setting_only:
        return _switch_implicit_invocation(current, implicit_invocation, result)
    if (any(_agent_file_will_change(source, target, mode)
            for source, target, kind in planned if kind == "agent")
            or any(item["kind"] == "agent" and (Path(item["target"]).exists() or Path(item["target"]).is_symlink())
                   for item in stale)):
        warnings.append(RESTART_NOTICE)
    transaction = _Transaction(checked)
    path_written = False
    try:
        runtime_root = repo_root() if mode == "symlink" else share_dir()
        artifacts = []
        if mode == "copy":
            transaction.replace(repo_root(), runtime_root, "distribution")
            artifacts.append({"kind": "distribution", "source": str(repo_root()), "target": str(runtime_root), "fingerprint": _distribution_fingerprint(runtime_root), "fingerprint_schema": 2})
        for source, target, kind in planned:
            actual_source = runtime_root / source.relative_to(repo_root())
            # Batch/Python entry points are always regular files, even in symlink mode.
            placement = "copy" if os.name == "nt" and kind == "executable" else mode
            if kind == "skill" and mode == "copy" and implicit_invocation == "on":
                placement = "implicit"
            if kind == "executable" and os.name != "nt" and mode == "copy":
                placement = "executable"
            previous = transaction.replace(actual_source, target, placement)
            item = {"kind": kind, "source": str(actual_source), "target": str(target), "fingerprint": artifact_fingerprint(target)}
            if kind == "agent" and target.is_symlink():
                item["content_fingerprint"] = hashlib.sha256(target.read_bytes()).hexdigest()
            previous_backup = managed.get(str(target), {}).get("previous_backup")
            if previous_backup or str(target) in adopted:
                item["previous_backup"] = previous_backup or str(previous)
            artifacts.append(item)
        transaction.text(pointer, json.dumps({"root": str(runtime_root.resolve())}, indent=2) + "\n")
        artifacts.append({"kind": "runtime", "target": str(pointer), "fingerprint": artifact_fingerprint(pointer)})
        for item in stale:
            if item.get("previous_backup"):
                transaction.replace(Path(item["previous_backup"]), Path(item["target"]))
            else:
                transaction.remove(Path(item["target"]))
        provenance = source_identity(repo_root())
        if mode == "copy" and _distribution_fingerprint(repo_root()) != _distribution_fingerprint(share_dir()):
            raise InstallError("The product tree changed while installing")
        if path_before != path_after:
            if user_path.read() != path_before:
                raise InstallError("User PATH changed after preview; review the installation again")
            path_written = True
            user_path.write(path_after)
        manifest = {**provenance, "schema": 2, "version": VERSION, "mode": mode, "installed_at": int(time.time()), "repo_root": str(repo_root()),
                    "implicit_invocation": implicit_invocation,
                    "artifacts": artifacts, "config_path": str(config_path), "config_changes": [],
                    "user_path": previous_path if previous_path and previous_path.get("added") else ownership,
                    "backup_dir": str(transaction.root)}
        transaction.text(manifest_path(), json.dumps(manifest, indent=2, sort_keys=True) + "\n", 0o600)
    except Exception as exc:
        _rollback(transaction, path_written, path_before, path_after)
        raise InstallError(f"Installation failed and was rolled back: {exc}. Backups: {transaction.root}") from exc
    return {**result, "changed": True, "needs_confirmation": False, "manifest": str(manifest_path())}


def uninstall(*, dry_run: bool = False) -> dict[str, Any]:
    manifest = load_manifest()
    if not manifest:
        return {"changed": False, "dry_run": dry_run, "actions": [], "warnings": ["Not installed"]}
    _protect_config(manifest)
    actions, warnings, removable, preserved = [], [], [], []
    checked = {}
    for item in reversed(manifest.get("artifacts", [])):
        target = Path(item["target"])
        if not target.exists() and not target.is_symlink():
            if item.get("previous_backup"):
                warnings.append(f"Adopted path missing: {target}. Check original backup: {item['previous_backup']}")
                preserved.append(item)
            continue
        if not dry_run:
            checked[target] = _artifact_state(target)
        if not artifact_matches(item):
            warnings.append(f"Preserved modified installed path: {target}")
            preserved.append(item)
            continue
        previous = item.get("previous_backup")
        if previous and not Path(previous).exists() and not Path(previous).is_symlink():
            raise InstallError(f"Original artifact backup missing; preserve installation and restore backup: {previous}")
        actions.append(f"restore original: {target}" if previous else f"remove: {target}")
        removable.append(item)
    path_before = path_after = None
    if os.name == "nt" and manifest.get("user_path"):
        path_before, path_after = user_path.removal(manifest["user_path"])
        if path_before != path_after:
            actions.append(f"remove owned user PATH entry: {manifest['user_path']['entry']}")
    result = {"changed": False, "dry_run": dry_run, "actions": actions, "warnings": warnings}
    if dry_run:
        return result
    transaction = _Transaction(checked)
    path_written = False
    try:
        for item in removable:
            target = Path(item["target"])
            if item.get("previous_backup"):
                transaction.replace(Path(item["previous_backup"]), target)
            else:
                transaction.remove(target)
        if path_before != path_after:
            if user_path.read() != path_before:
                raise InstallError("User PATH changed during uninstall; retry after reviewing it")
            path_written = True
            user_path.write(path_after)
        if preserved:
            residue = {**manifest, "status": "uninstall-residue", "artifacts": preserved,
                       "config_changes": [], "retired_config_changes": [], "user_path": None}
            transaction.text(manifest_path(), json.dumps(residue, indent=2, sort_keys=True) + "\n", 0o600)
            warnings.append("Recovery manifest retained for modified files; resolve them and rerun uninstall from a source checkout.")
        else:
            transaction.remove(manifest_path())
    except Exception as exc:
        _rollback(transaction, path_written, path_before, path_after)
        raise InstallError(f"Uninstall failed and was rolled back: {exc}. Backups: {transaction.root}") from exc
    return {**result, "changed": True}
