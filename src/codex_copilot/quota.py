from __future__ import annotations

import hashlib
import json
import math
import os
import queue
import sqlite3
import subprocess
import tempfile
import threading
import time
from contextlib import closing
from dataclasses import asdict, dataclass, fields, replace
from pathlib import Path
from typing import Any

from .paths import state_dir
from . import VERSION
from .process import codex_command
from . import process_tree
from .routing import QuotaBand, band_for_windows


@dataclass(frozen=True)
class Window:
    used_percent: float
    remaining_percent: float
    duration_mins: int | None
    resets_at: int | None


@dataclass(frozen=True)
class QuotaSnapshot:
    fetched_at: int
    band: str
    effective_remaining_percent: float | None
    primary: Window | None
    secondary: Window | None
    plan_type: str | None
    credits_balance: str | None
    reset_credits_available: int
    reached_type: str | None
    spend_control_reached: bool
    source: str
    error: str | None = None
    error_category: str | None = None
    retryable: bool | None = None
    quota_status: dict[str, Any] | None = None
    permission: str = "legacy"
    restriction: str | None = None
    scope: str | None = None
    spend_confirmed: bool = False
    individual_clear: bool = False
    reached_clear: bool = False
    limits: tuple[str, ...] = ()
    observation: int | None = None
    comparable: bool = True
    denial_windows: int | None = None

    @property
    def blocked(self) -> bool:
        return (self.permission not in {"legacy", "allowed"} or self.restriction is not None
                or self.spend_control_reached or bool(self.reached_type))

    def verified_shape(self) -> tuple[int, ...]:
        """Evidence for clearing individual holds, independent of other active limits."""
        now = time.time()
        if (not self.comparable or self.permission != "allowed" or not self.scope or not self.primary
                or type(self.fetched_at) is not int or not 0 <= now - self.fetched_at <= 60):
            return ()
        windows = (self.primary, self.secondary) if self.secondary else (self.primary,)
        expected_minutes = (10080,) if len(windows) == 1 and self.primary.duration_mins == 10080 else (300, 10080)
        if any(type(w.resets_at) is not int or not now < w.resets_at < 253402300800
               or type(w.duration_mins) is not int or w.duration_mins != expected
               for w, expected in zip(windows, expected_minutes)):
            return ()
        return tuple(w.duration_mins for w in windows)

    def to_dict(self) -> dict[str, Any]:
        result = asdict(self)
        result["account_continuity"] = "comparable" if self.scope else "unknown"
        result.pop("scope")
        for key in ("spend_confirmed", "individual_clear", "reached_clear", "limits", "observation",
                    "comparable", "denial_windows"):
            result.pop(key)
        result["ordinary_usage_blocked"] = self.blocked
        result["quota_status"] = self.quota_status or _status(self, cache_status="not_checked")
        return result


def _status(snapshot: QuotaSnapshot, *, cache_status: str, phase: str | None = None,
            exit_code: int | None = None) -> dict[str, Any]:
    return {"read_success": snapshot.source == "app-server",
            "available": snapshot.source != "unavailable" and snapshot.band != "unknown",
            "source": snapshot.source, "cache_status": cache_status,
            "error_category": snapshot.error_category, "retryable": snapshot.retryable,
            "phase": phase, "process_exit_code": exit_code,
            "next_step": snapshot.error}


def _object(raw: Any, label: str) -> dict[str, Any]:
    if raw is None:
        return {}
    if not isinstance(raw, dict):
        raise ValueError(f"Invalid quota {label}: expected an object")
    return raw


def _window(raw: dict[str, Any] | None) -> Window | None:
    raw = _object(raw, "window")
    if not raw or raw.get("usedPercent") is None:
        return None
    used = float(raw["usedPercent"])
    if type(raw["usedPercent"]) not in (float, int) or not math.isfinite(used) or not 0 <= used <= 100:
        raise ValueError("Invalid quota usedPercent")
    return Window(
        used_percent=used,
        remaining_percent=max(0.0, min(100.0, 100.0 - used)),
        duration_mins=raw.get("windowDurationMins") if type(raw.get("windowDurationMins")) is int else None,
        resets_at=raw.get("resetsAt") if type(raw.get("resetsAt")) is int else None,
    )


def _restriction(limits: dict[str, Any]) -> str | None:
    if limits.get("rateLimitReachedType") is not None and not limits["rateLimitReachedType"]:
        return "invalid_limits"
    if limits.get("spendControlReached") is not None and type(limits["spendControlReached"]) is not bool:
        return "invalid_limits"
    individual = _object(limits.get("individualLimit"), "individualLimit")
    if limits.get("individualLimit") is not None and (not isinstance(individual.get("limit"), str)
                                                      or not individual["limit"]):
        return "invalid_limits"
    if individual and individual.get("limit") != "unlimited":
        remaining = individual.get("remainingPercent")
        if type(remaining) is not int or not 0 <= remaining <= 100:
            return "invalid_limits"
    return None


def _denial_windows(views: list[dict[str, Any]]) -> int | None:
    """Retain window evidence for a hold even if parsing its mirror fails. Never authorizes release."""
    durations = set()
    for view in views:
        count = 0
        for slot in ("primary", "secondary"):
            try:
                window = _window(view.get(slot))
            except (ValueError, TypeError, OverflowError):
                continue
            if window:
                count += 1
                durations.add(window.duration_mins if window.duration_mins in (300, 10080) else 1)
        if count == 2:
            return 2
    if {300, 10080} <= durations:
        return 2
    return max(durations, default=None)


def snapshot_from_result(result: dict[str, Any], source: str = "app-server") -> QuotaSnapshot:
    """Resolve only the Codex bucket. Never reinterpret a malformed reply as a transport failure."""
    result = _object(result, "result")
    allowed = result.get("ordinaryUsageAllowed")
    permission = ("legacy" if "ordinaryUsageAllowed" not in result else
                  "allowed" if allowed is True else "denied" if allowed is False else
                  "unknown" if allowed is None else "invalid")
    reason = None
    account = result.get("accountId")
    valid_id = isinstance(account, str) and bool(account.strip())
    scope = hashlib.sha256(("codex\0" + account).encode()).hexdigest() if valid_id else None
    if account is not None and not valid_id:
        reason = reason or "invalid_scope"
    holds = {"ordinary_denied"} if permission == "denied" else set()
    # A malformed sibling view must not hide a positive denial in a Codex view.
    raw_map = result.get("rateLimitsByLimitId")
    raw_bucket = raw_map.get("codex") if isinstance(raw_map, dict) else None
    codex_views = []
    for view in (result.get("rateLimits"), raw_bucket):
        if isinstance(view, dict) and view.get("limitId") in (None, "codex"):
            codex_views.append(view)
            if view.get("spendControlReached") is True:
                holds.add("spend_control")
            if view.get("rateLimitReachedType"):
                holds.add("limit_reached")
            individual = view.get("individualLimit")
            if isinstance(individual, dict) and individual.get("remainingPercent") == 0 and individual.get("limit") != "unlimited":
                holds.add("individual_limit")
    try:
        default = _object(result.get("rateLimits"), "rateLimits")
        buckets = _object(result.get("rateLimitsByLimitId"), "rateLimitsByLimitId")
        limits = _object(buckets.get("codex") if buckets else default, "codex")
        if (buckets and not limits) or limits.get("limitId") not in (None, "codex"):
            reason = reason or "bucket_mismatch"
        views = [limits]
        if buckets and default and default.get("limitId") in (None, "codex"):
            views.append(default)
        for view in views:
            problem = _restriction(view)
            if problem:
                reason = reason or problem
        if len(views) == 2:
            # A partial mirror cannot prove that the other view's weekly window vanished.
            limits = dict(limits)
            if "planType" in default and "planType" in limits and default["planType"] != limits["planType"]:
                reason = reason or "bucket_mismatch"
            for name in ("primary", "secondary"):
                left, right = limits.get(name), default.get(name)
                if left == right:
                    continue
                if left is None or right is None:
                    limits[name] = right if left is None else left
                    reason = reason or "window_mismatch"
                else:
                    first, second = _window(left), _window(right)
                    if not first or not second or (first.duration_mins, first.resets_at) != (second.duration_mins, second.resets_at):
                        reason = reason or "window_mismatch"
                    elif second.used_percent > first.used_percent:
                        limits[name] = right
        primary, secondary = _window(limits.get("primary")), _window(limits.get("secondary"))
        for key in ("primary", "secondary"):
            part = limits.get(key) or {}
            reset = part.get("resetsAt")
            if part.get("windowDurationMins") is not None and type(part["windowDurationMins"]) is not int:
                reason = reason or "window_mismatch"
            if reset is not None and type(reset) is not int:
                reason = reason or "window_mismatch"
        # A weekly-only response has no five-hour denominator. Preserve the
        # single-window thresholds without inventing five-hour capacity.
        if not primary and secondary and secondary.duration_mins == 10080 and limits.get("primary") is None:
            primary, secondary = secondary, None
            limits = dict(limits, primary=limits["secondary"], secondary=None)
        single_week = primary and not secondary and primary.duration_mins == 10080
        for window, expected in ((primary, 10080 if single_week else 300), (secondary, 10080)):
            if window and window.duration_mins is not None and (
                    type(window.duration_mins) is not int or window.duration_mins != expected):
                reason = reason or "window_mismatch"
        if any(limits.get(key) is not None and window is None
               for key, window in (("primary", primary), ("secondary", secondary))):
            reason = reason or "window_mismatch"
        if permission == "allowed" and any(w and type(w.resets_at) is int
                and not time.time() < w.resets_at < 253402300800
                for w in (primary, secondary)):
            reason = reason or "window_mismatch"
        if secondary and not primary:
            reason = reason or "window_mismatch"
        credits = _object(limits.get("credits"), "credits")
        resets = _object(result.get("rateLimitResetCredits"), "rateLimitResetCredits")
        reset_count = int(resets.get("availableCount") or 0)
    except (ValueError, TypeError, OverflowError):
        reason = next(iter(sorted(holds)), reason)
        return replace(unknown_snapshot(_DIAGNOSTICS["protocol_error"][0], category="protocol_error"),
                       comparable=False, denial_windows=_denial_windows(codex_views) if holds else None,
                       source=source, permission=permission, scope=scope, limits=tuple(sorted(holds)), restriction=reason or "invalid_limits",
                       band="critical" if reason in HARD_LIMITS else "unknown")
    comparable = reason is None
    reason = ("spend_control" if "spend_control" in holds else next(iter(sorted(holds)), reason))
    remaining = [w.remaining_percent for w in (primary, secondary) if w]
    band = band_for_windows(primary.remaining_percent if primary else None,
                            secondary.remaining_percent if secondary else None,
                            primary_minutes=primary.duration_mins if primary else None,
                            secondary_minutes=secondary.duration_mins if secondary else None)
    if reason in HARD_LIMITS:
        band = QuotaBand.CRITICAL
    elif reason or permission in {"unknown", "invalid"}:
        band = QuotaBand.UNKNOWN
    return QuotaSnapshot(
        fetched_at=int(time.time()), band=band.value,
        effective_remaining_percent=min(remaining) if remaining else None,
        primary=primary, secondary=secondary, plan_type=limits.get("planType"),
        credits_balance=credits.get("balance"), reset_credits_available=reset_count,
        reached_type=limits.get("rateLimitReachedType"),
        spend_control_reached=limits.get("spendControlReached") is True,
        spend_confirmed=any(v.get("spendControlReached") is False for v in views),
        reached_clear=any("rateLimitReachedType" in v and v["rateLimitReachedType"] is None for v in views),
        individual_clear=any(v.get("individualLimit") for v in views),
        limits=tuple(sorted(holds)), comparable=comparable,
        denial_windows=_denial_windows(codex_views) if holds and not comparable else None,
        source=source, permission=permission, restriction=reason, scope=scope,
    )


HARD_LIMITS = {"ordinary_denied", "spend_control", "limit_reached", "individual_limit"}


_DIAGNOSTICS = {
    "permission_denied": ("Quota query was denied permission; use host-approved invocation for this command.", True),
    "state_initialization_failed": ("App Server could not initialize local state; check host permissions and state availability.", True),
    "process_exit": ("App Server ended before returning quota; inspect the resolved executable, failure phase and natural exit code before changing the installation.", True),
    "authentication_failed": ("Quota query requires a valid ChatGPT login.", False),
    "initialization_failed": ("App Server initialization failed.", False),
    "timeout": ("App Server quota query timed out.", True),
    "protocol_error": ("App Server returned an invalid quota response.", False),
    "state_write_failed": ("Quota was read, but its local cache could not be written; use host-approved access for local state.", True),
}


class QuotaReadError(RuntimeError):
    """A fixed diagnostic; raw child output must never leave the reader."""

    def __init__(self, category: str, *, phase: str | None = None, exit_code: int | None = None):
        self.category = category
        self.phase = phase
        self.exit_code = exit_code
        super().__init__(_DIAGNOSTICS[category][0])


def _failure_category(exc: Exception) -> str:
    if isinstance(exc, QuotaReadError):
        return exc.category
    if isinstance(exc, PermissionError):
        return "permission_denied"
    if isinstance(exc, (TimeoutError, subprocess.TimeoutExpired)):
        return "timeout"
    if isinstance(exc, (ValueError, KeyError, TypeError)):
        return "protocol_error"
    return "process_exit"


def _stderr_category(raw: bytes, default: str = "process_exit") -> str:
    # Inspect only the bounded in-memory tail. Never return or persist its text.
    text = raw.decode("utf-8", errors="replace").lower()
    if "failed to initialize sqlite state runtime" in text or "failed to initialize state runtime" in text:
        return "state_initialization_failed"
    if "permission denied" in text or "operation not permitted" in text or "access is denied" in text:
        return "permission_denied"
    if "not logged in" in text or "authentication required" in text or "unauthorized" in text:
        return "authentication_failed"
    return default


def unknown_snapshot(error: str, *, category: str | None = None) -> QuotaSnapshot:
    return QuotaSnapshot(
        fetched_at=int(time.time()),
        band=QuotaBand.UNKNOWN.value,
        effective_remaining_percent=None,
        primary=None,
        secondary=None,
        plan_type=None,
        credits_balance=None,
        reset_credits_available=0,
        reached_type=None,
        spend_control_reached=False,
        source="unavailable",
        error=error,
        error_category=category,
        retryable=_DIAGNOSTICS[category][1] if category else None,
    )


def _read_rpc_result(timeout: float) -> dict[str, Any]:
    if timeout <= 0:
        raise TimeoutError("Quota timeout must be positive")
    deadline = time.monotonic() + timeout
    try:
        proc, job = process_tree.start(
            codex_command(["app-server", "--listen", "stdio://"]),
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True, encoding="utf-8", errors="strict", bufsize=1,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise QuotaReadError(_failure_category(exc), phase="startup") from None
    assert proc.stdin is not None
    assert proc.stdout is not None
    assert proc.stderr is not None
    messages = [
        {
            "method": "initialize",
            "id": 0,
            "params": {
                "clientInfo": {
                    "name": "codex_copilot",
                    "title": "Codex Copilot",
                    "version": VERSION,
                }
            },
        },
        {"method": "initialized", "params": {}},
        {"method": "account/rateLimits/read", "id": 1},
    ]
    inbox: queue.Queue[tuple[str, Any]] = queue.Queue(maxsize=64)
    stop = threading.Event()
    phase = "initialize"

    def deliver(kind: str, value: Any) -> None:
        while not stop.is_set():
            try:
                inbox.put((kind, value), timeout=0.1)
                return
            except queue.Full:
                pass

    def read_stdout() -> None:
        try:
            for line in proc.stdout:
                if stop.is_set():
                    return
                deliver("line", line)
            deliver("eof", None)
        except (OSError, ValueError) as exc:
            deliver("error", exc)

    stderr_tail = bytearray()
    stderr_lock = threading.Lock()

    def read_stderr() -> None:
        try:
            while True:
                chunk = proc.stderr.buffer.read1(4096)
                if not chunk:
                    return
                with stderr_lock:
                    stderr_tail.extend(chunk)
                    del stderr_tail[:-8192]
        except (OSError, ValueError):
            return

    def child_failure(default: str = "process_exit") -> QuotaReadError:
        # Observe the child's own exit before cleanup. Never report our kill code.
        remaining = max(0.0, deadline - time.monotonic())
        try:
            code = proc.wait(timeout=min(0.2, remaining))
        except subprocess.TimeoutExpired:
            code = None
        stderr_reader.join(timeout=min(0.2, max(0.0, deadline - time.monotonic())))
        with stderr_lock:
            return QuotaReadError(_stderr_category(bytes(stderr_tail), default), phase=phase, exit_code=code)

    stderr_reader = threading.Thread(target=read_stderr, name="codex-copilot-quota-stderr", daemon=True)
    stderr_reader.start()

    reader = threading.Thread(target=read_stdout, name="codex-copilot-quota-reader", daemon=True)
    reader.start()
    def send(message: dict[str, Any]) -> None:
        proc.stdin.write(json.dumps(message, separators=(",", ":")) + "\n")
        proc.stdin.flush()

    try:
        send(messages[0])
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError(f"App Server did not return quota within {timeout:g}s")
            try:
                kind, line = inbox.get(timeout=remaining)
            except queue.Empty:
                raise TimeoutError(f"App Server did not return quota within {timeout:g}s") from None
            if kind == "eof":
                raise child_failure()
            if kind == "error":
                raise QuotaReadError("protocol_error") from None
            try:
                message = json.loads(line)
            except ValueError:
                raise QuotaReadError("protocol_error") from None
            if not isinstance(message, dict):
                raise QuotaReadError("protocol_error")
            if message.get("id") == 0:
                if phase != "initialize":
                    raise QuotaReadError("protocol_error")
                if "error" in message:
                    category = _stderr_category(json.dumps(message["error"]).encode(), "initialization_failed")
                    raise QuotaReadError(category)
                if not isinstance(message.get("result"), dict):
                    raise QuotaReadError("protocol_error")
                send(messages[1])
                phase = "quota_read"
                send(messages[2])
                continue
            if message.get("id") == 1:
                if phase != "quota_read":
                    raise QuotaReadError("protocol_error")
                if "error" in message:
                    raise QuotaReadError(_stderr_category(json.dumps(message["error"]).encode(), "protocol_error"))
                result = message.get("result")
                if not isinstance(result, dict):
                    raise QuotaReadError("protocol_error")
                return result
    except BrokenPipeError:
        raise child_failure() from None
    except (OSError, ValueError, RuntimeError, TimeoutError) as exc:
        if getattr(exc, "phase", None) is None:
            exc.phase = phase
        if getattr(exc, "exit_code", None) is None:
            exc.exit_code = proc.poll()
        raise
    finally:
        stop.set()
        try:
            process_tree.stop(proc, job)
        finally:
            reader.join(timeout=1)
            stderr_reader.join(timeout=1)
            try:
                try:
                    proc.stdin.close()
                except BrokenPipeError:
                    # The stopped child may have closed its input before the
                    # buffered writer flushes. Preserve the RPC result/error.
                    pass
            finally:
                try:
                    proc.stdout.close()
                finally:
                    proc.stderr.close()
        if reader.is_alive() or stderr_reader.is_alive():
            raise QuotaReadError("process_exit")


def cache_path() -> Path:
    return state_dir() / "quota-cache.json"


ACCESS_ID = 0x43435141


def _access_path() -> Path:
    return state_dir() / "quota-access.sqlite3"


def _cache_payload(snapshot: QuotaSnapshot, started: int) -> dict[str, Any]:
    payload = dict(asdict(snapshot), observation=started)
    payload.pop("quota_status", None)
    return payload


def _fingerprint(payload: dict[str, Any]) -> str:
    # Older serializers omit null diagnostics. Never default permission or window data.
    normalized = {"error_category": None, "retryable": None, **payload}
    return hashlib.sha256(json.dumps(normalized, sort_keys=True).encode()).hexdigest()


def _access_state() -> tuple[int, str | None, str | None]:
    """A restrictive observation outlives the 60s positive cache and old clients."""
    path = _access_path()
    if path.is_symlink():
        return 0, "access_unavailable", None
    try:
        path.stat()
    except FileNotFoundError:
        return 0, None, None
    except OSError:
        return 0, "access_unavailable", None
    try:
        with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
            if db.execute("PRAGMA application_id").fetchone()[0] != ACCESS_ID:
                return 0, "access_unavailable", None
            if db.execute("PRAGMA user_version").fetchone()[0] != 2:
                # Never reuse a positive legacy cache before migration.
                return 0, "access_unavailable", None
            observed, hold, digest = db.execute("SELECT observed, hold, digest FROM access WHERE id=1").fetchone()
            if type(observed) is int and (hold is None or isinstance(hold, str) and hold):
                # Without a live identity we cannot exclude a prior restricted account.
                if not hold and db.execute("SELECT 1 FROM restrictions LIMIT 1").fetchone():
                    hold = "account_unverified"
                return observed, hold, digest
            return 0, "access_unavailable", None
    except (OSError, sqlite3.Error, TypeError, ValueError):
        return 0, "access_unavailable", None


def _held(reason: str, snapshot: QuotaSnapshot | None = None) -> QuotaSnapshot:
    snapshot = snapshot or unknown_snapshot("A fresh trusted quota observation is required")
    return replace(snapshot, restriction=reason, band="critical" if reason in HARD_LIMITS else "unknown")


def _prepare_access(db: sqlite3.Connection, created: bool) -> None:
    """Called under BEGIN IMMEDIATE. No v0 DDL is committed apart from its first observation."""
    if created:
        db.execute(f"PRAGMA application_id={ACCESS_ID}")
        db.execute("CREATE TABLE access (id INTEGER PRIMARY KEY, observed INTEGER, hold TEXT, digest TEXT NOT NULL)")
    else:
        if db.execute("PRAGMA application_id").fetchone()[0] != ACCESS_ID:
            raise OSError("Unexpected quota access state")
        version = db.execute("PRAGMA user_version").fetchone()[0]
        if version == 2:
            return
        if version != 0:
            raise OSError("Unsupported quota access state")
        objects = set(db.execute("SELECT type,name FROM sqlite_master WHERE name NOT LIKE 'sqlite_%'"))
        def columns(table):
            return [(name, kind, required, pk) for _, name, kind, required, _, pk, _
                    in db.execute(f"PRAGMA table_xinfo({table})")]
        if (objects != {("table", "access"), ("table", "restrictions")}
                or columns("access") != [("id", "INTEGER", 0, 1), ("observed", "INTEGER", 0, 0),
                                         ("hold", "TEXT", 0, 0), ("digest", "TEXT", 1, 0)]
                or columns("restrictions") != [("scope", "TEXT", 0, 1), ("hold", "TEXT", 1, 0),
                                                ("windows", "INTEGER", 0, 0)]):
            raise OSError("Unrecognized legacy quota database")
        db.execute("ALTER TABLE restrictions RENAME TO old_restrictions")
    db.execute("""CREATE TABLE restrictions (scope TEXT NOT NULL, hold TEXT NOT NULL,
                  windows INTEGER, PRIMARY KEY(scope, hold))""")
    if not created:
        db.execute("INSERT INTO restrictions SELECT scope,hold,windows FROM old_restrictions")
        db.execute("DROP TABLE old_restrictions")
    db.execute("PRAGMA user_version=2")


def _record_access(snapshot: QuotaSnapshot, started: int) -> QuotaSnapshot:
    # Serialize the last trusted observation separately from the replaceable JSON cache.
    # A delayed, earlier read cannot overwrite a newer denial or resurrect an old account.
    path = _access_path()
    if path.is_symlink():
        raise OSError("Unexpected quota access path")
    try:
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError:
        created = False
    else:
        os.close(fd)
        created = True
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=rw", uri=True)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        _prepare_access(db, created)
        row = db.execute("SELECT observed, hold FROM access WHERE id=1").fetchone()
        if row is None and (created or not db.execute("SELECT 1 FROM access").fetchone()):
            row = (0, None)
        if not row or type(row[0]) is not int or (row[1] is not None and not isinstance(row[1], str)):
            raise OSError("Invalid quota observation")
        prior, hold = row
        if started <= prior and not snapshot.blocked:
            return _held(hold or "observation_order")
        key = snapshot.scope or ""
        shape = snapshot.verified_shape() if started > prior else ()
        clear = {"ordinary_denied": snapshot.permission == "allowed",
                 "spend_control": snapshot.spend_confirmed,
                 "individual_limit": snapshot.individual_clear,
                 "limit_reached": snapshot.reached_clear}
        active = set(snapshot.limits)
        if snapshot.blocked:
            active.add(snapshot.restriction or "permission_unavailable")
        # v0 stored counts. For a known single window also distinguish weekly and five-hour.
        evidence = None
        if snapshot.primary:
            duration = snapshot.primary.duration_mins
            evidence = 2 if snapshot.secondary else duration if duration in (300, 10080) else 1
        rows = db.execute("SELECT scope, hold, windows FROM restrictions WHERE scope IN (?, '')", (key,)).fetchall()
        for scope, reason, previous in rows:
            compatible = shape and (previous in (None, len(shape), evidence) or len(shape) == 2)
            if (compatible and reason not in active and
                    (reason not in HARD_LIMITS or (scope == key and scope and clear[reason]))):
                db.execute("DELETE FROM restrictions WHERE scope=? AND hold=?", (scope, reason))
        for reason in active:
            db.execute("""INSERT INTO restrictions VALUES (?, ?, ?)
                          ON CONFLICT(scope,hold) DO UPDATE SET windows=CASE
                          WHEN excluded.windows IS NULL THEN windows
                          WHEN excluded.windows=1 THEN coalesce(windows, 1)
                          WHEN windows IS NULL OR windows=1 OR windows=excluded.windows THEN excluded.windows
                          ELSE 2 END""",
                       (key, reason, snapshot.denial_windows or evidence))
        pending = {r[0] for r in db.execute("SELECT hold FROM restrictions WHERE scope IN (?, '')", (key,))}
        hold = min(pending, key=lambda h: (h not in HARD_LIMITS, h != "spend_control", h), default=None)
        if hold is None and not shape and db.execute("SELECT 1 FROM restrictions").fetchone():
            hold = "account_unverified"
        result = _held(hold, snapshot) if hold and hold != snapshot.restriction else snapshot
        if started <= prior:
            # Persist the late denial under its own key, never use it for settings.
            result = _held(result.restriction or "observation_order")
        result = replace(result, observation=started)
        db.execute("INSERT OR REPLACE INTO access VALUES (1, ?, ?, ?)",
                   (max(prior, started), hold, _fingerprint(_cache_payload(result, started))))
        return result


def cached_quota(*, ttl: int = 60) -> QuotaSnapshot | None:
    """Inspect the last observation for diagnostics only. Never authorize work from it."""
    return _cached_snapshot(cache_path(), ttl, source="cache")


def _cached_snapshot(cache: Path, ttl: int, *, source: str) -> QuotaSnapshot | None:
    return _inspect_cache(cache, ttl, source=source)[0]


def _inspect_cache(cache: Path, ttl: int, *, source: str) -> tuple[QuotaSnapshot | None, str]:
    """Load a recent successful app-server result and label its cache use."""
    observed, hold, digest = _access_state()
    if hold:
        # Denials are never a new Start observation. A normal status check must
        # be able to obtain fresh permission through get_quota.
        return _held(hold), "restricted"
    try:
        raw = json.loads(cache.read_text(encoding="utf-8"))
        if not isinstance(raw, dict) or type(raw.get("fetched_at")) not in (int, float):
            return None, "invalid"
        if not observed or raw.get("observation") != observed or "permission" not in raw:
            return None, "invalid"
        age = time.time() - raw["fetched_at"]
        if not 0 <= age <= ttl:
            return None, "expired" if age > ttl else "invalid"
        if _fingerprint(raw) != digest:
            return None, "invalid"
        snapshot = _snapshot_from_dict(raw)
        # The cache is written only after a successful live read. Keeping this
        # provenance check prevents an unavailable or prior fallback result from
        # becoming a future source of authority.
        if snapshot.source != "app-server" or snapshot.error_category or snapshot.error:
            return None, "invalid"
        if not snapshot.blocked and snapshot.permission == "allowed" and any(
                w and w.resets_at is not None and w.resets_at <= time.time()
                for w in (snapshot.primary, snapshot.secondary)):
            return None, "expired"
        snapshot = replace(snapshot, source=source, quota_status=None)
        return replace(snapshot, quota_status=_status(snapshot, cache_status="valid")), "valid"
    except FileNotFoundError:
        return None, "missing"
    except OSError:
        return None, "unreadable"
    except (ValueError, KeyError, TypeError, AttributeError, RecursionError):
        return None, "invalid"


def get_quota(*, refresh: bool = False, timeout: float = 20.0, ttl: int = 60) -> QuotaSnapshot:
    cache = cache_path()
    # Keep --refresh compatible. Only a live read identifies the active account.
    try:
        started = time.time_ns()
        snapshot = snapshot_from_result(_read_rpc_result(timeout))
        try:
            cache.parent.mkdir(parents=True, exist_ok=True)
            snapshot = _record_access(snapshot, started)
            _atomic_json(cache, _cache_payload(snapshot, started))
        except (OSError, sqlite3.Error):
            # A successful live observation remains authoritative even if caching fails.
            observed, hold, _ = _access_state()
            if observed > started or (observed == started and snapshot.observation is None):
                reason = snapshot.restriction if snapshot.restriction in HARD_LIMITS else hold
                snapshot = _held(reason or snapshot.restriction or "observation_order")
            elif observed != started and not snapshot.blocked:
                snapshot = _held(hold or "access_unavailable", snapshot)
            snapshot = replace(snapshot, error=_DIAGNOSTICS["state_write_failed"][0],
                               error_category="state_write_failed", retryable=True)
            return replace(snapshot, quota_status=_status(snapshot, cache_status="write_failed", phase="cache_write"))
        return replace(snapshot, quota_status=_status(snapshot, cache_status="valid"))
    except (OSError, ValueError, KeyError, TypeError, RuntimeError, TimeoutError, subprocess.SubprocessError) as exc:
        category = _failure_category(exc)
        message, retryable = _DIAGNOSTICS[category]
        cached, cache_state = _inspect_cache(cache, ttl, source="cache")
        if cached and not cached.blocked:
            cached = None
        if category in {"authentication_failed", "protocol_error"} and not (cached and cached.blocked):
            cached = _held("access_unavailable")
        if cached:
            snapshot = replace(cached, error=message, error_category=category, retryable=retryable)
        else:
            snapshot = unknown_snapshot(message, category=category)
        return replace(snapshot, quota_status=_status(snapshot, cache_status=cache_state,
                       phase=getattr(exc, "phase", "quota_read"), exit_code=getattr(exc, "exit_code", None)))


def _snapshot_from_dict(raw: dict[str, Any]) -> QuotaSnapshot:
    def convert(value: dict[str, Any] | None) -> Window | None:
        return Window(**value) if value else None

    return QuotaSnapshot(
        **{
            **{key: value for key, value in raw.items() if key in {f.name for f in fields(QuotaSnapshot)} and key != "quota_status"},
            "primary": convert(raw.get("primary")),
            "secondary": convert(raw.get("secondary")),
        }
    )


def _atomic_json(path: Path, data: dict[str, Any]) -> None:
    temporary = tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=path.parent, prefix=f".{path.name}.", suffix=".tmp", delete=False
    )
    try:
        with temporary:
            json.dump(data, temporary, indent=2, sort_keys=True)
            temporary.write("\n")
        os.replace(temporary.name, path)
    finally:
        Path(temporary.name).unlink(missing_ok=True)
