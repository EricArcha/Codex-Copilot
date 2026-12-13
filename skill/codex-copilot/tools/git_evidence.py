#!/usr/bin/env python3
"""Read-only, local Git worktree evidence; never captures file contents."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys


class EvidenceUnavailable(Exception):
    """Fixed, user-facing reason without paths or Git configuration values."""


def git(root, *args, check=True, stdin=None):
    env = dict(os.environ, GIT_OPTIONAL_LOCKS='0', GIT_NO_LAZY_FETCH='1')
    return subprocess.run(['git', '-c', 'core.fsmonitor=false', '-C', str(root), *args],
                          check=check, input=stdin, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env).stdout


def filter_overrides(root, tracked):
    """Refuse filtered paths before status can pass tracked content to a driver."""
    keys = git(root, 'config', '--null', '--name-only', '--list').split(b'\0')
    drivers = set()
    for key in keys:
        if key.startswith(b'filter.') and key.endswith((b'.clean', b'.process')):
            name = key[len(b'filter.'):key.rfind(b'.')]
            if not re.fullmatch(rb'[a-zA-Z0-9_.-]+', name):
                raise EvidenceUnavailable('Cannot safely disable a configured Git filter.')
            drivers.add(name)
    if not drivers:
        return []

    # Global LFS definitions are common, including in repositories without LFS.
    paths = [os.fsencode(name) for name in tracked]
    if paths:
        attrs = git(root, 'check-attr', '-z', '--stdin', 'filter', stdin=b'\0'.join(paths) + b'\0')
        fields = attrs.split(b'\0')
        if len(fields) != 3 * len(paths) + 1 or fields[-1]:
            raise EvidenceUnavailable('Git filter attributes are incomplete.')
        for i, name in enumerate(paths):
            path, attr, value = fields[3 * i:3 * i + 3]
            if path != name or attr != b'filter':
                raise EvidenceUnavailable('Git filter attributes could not be verified.')
            if value in drivers:
                raise EvidenceUnavailable('Tracked paths use a configured Git clean or process filter.')

    # Also disable known drivers for this invocation if attributes change
    # between inspection and status. Never write repository or user config.
    options = []
    for driver in sorted(drivers):
        for setting in ('clean=', 'process=', 'required=false'):
            options.extend(('-c', f'filter.{driver.decode("ascii")}.{setting}'))
    return options


def fingerprint(root, name):
    path = root
    parts = Path(name).parts
    try:
        for part in parts[:-1]:
            path = path / part
            if not stat.S_ISDIR(path.lstat().st_mode):
                return {'error': 'non-directory or symlink ancestor'}
        path = path / parts[-1]
        st = path.lstat()
        mode = stat.S_IMODE(st.st_mode)
        if stat.S_ISLNK(st.st_mode):
            return {'kind': 'symlink', 'mode': mode,
                    'sha256': hashlib.sha256(os.fsencode(os.readlink(path))).hexdigest()}
        if not stat.S_ISREG(st.st_mode):
            return {'kind': 'other', 'mode': mode}
        # O_NOFOLLOW where available; refuse a changed object during collection.
        fd = os.open(path, os.O_RDONLY | getattr(os, 'O_NOFOLLOW', 0))
        with os.fdopen(fd, 'rb') as f:
            before = os.fstat(f.fileno())
            if (before.st_dev, before.st_ino) != (st.st_dev, st.st_ino):
                return {'error': 'changed during collection'}
            h = hashlib.sha256()
            for chunk in iter(lambda: f.read(65536), b''):
                h.update(chunk)
            after = os.fstat(f.fileno())
        if (before.st_size, before.st_mtime_ns, before.st_ctime_ns) != (after.st_size, after.st_mtime_ns, after.st_ctime_ns):
            return {'error': 'changed during collection'}
        return {'kind': 'file', 'mode': mode, 'sha256': h.hexdigest()}
    except FileNotFoundError:
        return {'kind': 'missing'}
    except OSError:
        return {'error': 'unreadable'}


def snapshot(directory):
    root = Path(os.fsdecode(git(directory, 'rev-parse', '--show-toplevel').rstrip(b'\n')))
    head = git(root, 'rev-parse', '--verify', 'HEAD').decode().strip()
    branch = git(root, 'symbolic-ref', '-q', '--short', 'HEAD', check=False).decode().strip() or None
    index_by_path = {}
    for record in git(root, 'ls-files', '--stage', '-z').split(b'\0'):
        if record:
            metadata, name = record.split(b'\t', 1)
            if metadata.startswith(b'160000 '):
                raise EvidenceUnavailable('Cannot verify submodule contents from the parent index.')
            index_by_path.setdefault(os.fsdecode(name), []).append(metadata)
    overrides = filter_overrides(root, index_by_path)
    raw = git(root, *overrides, 'status', '--porcelain=v1', '-z', '--untracked-files=all',
              '--no-renames', '--ignore-submodules=all')
    entries = {}
    for item in raw.split(b'\0'):
        if not item:
            continue
        status, name = item[:2].decode('ascii'), os.fsdecode(item[3:])
        index = b'\0'.join(index_by_path.get(name, []))
        if name not in entries:
            entries[name] = {'statuses': [], 'index_sha256': hashlib.sha256(index).hexdigest(),
                             'worktree': fingerprint(root, name)}
        entries[name]['statuses'].append(status)
    return {'version': 1, 'root': str(root.resolve()), 'head': head, 'branch': branch, 'entries': entries,
            'limitations': ['Ignored files and clean tracked file contents are not captured.',
                            'Submodules, concurrent changes and inaccessible files may make evidence incomplete.']}


def validate(snapshot):
    def digest(value, sizes):
        return isinstance(value, str) and len(value) in sizes and re.fullmatch(r'[0-9a-f]+', value) is not None

    if (not isinstance(snapshot, dict) or type(snapshot.get('version')) is not int
            or snapshot['version'] != 1 or not isinstance(snapshot.get('root'), str)
            or not os.path.isabs(snapshot['root']) or not digest(snapshot.get('head'), (40, 64))
            or 'branch' not in snapshot or not (snapshot['branch'] is None or
                isinstance(snapshot['branch'], str) and bool(snapshot['branch']))
            or not isinstance(snapshot.get('entries'), dict)):
        raise ValueError('invalid baseline identity')
    for name, entry in snapshot['entries'].items():
        if (not isinstance(name, str) or not name or os.path.isabs(name)
                or '..' in Path(name).parts or not isinstance(entry, dict)
                or not isinstance(entry.get('statuses'), list) or not entry['statuses']
                or any(not isinstance(s, str) or len(s) != 2 or
                       any(c not in ' MADRCUT?!' for c in s) or s == '  ' for s in entry['statuses'])
                or not digest(entry.get('index_sha256'), (64,))):
            raise ValueError('invalid baseline entry')
        wt = entry.get('worktree')
        if not isinstance(wt, dict):
            raise ValueError('invalid worktree')
        if set(wt) == {'error'} and isinstance(wt['error'], str) and wt['error']:
            continue
        kind = wt.get('kind')
        if kind == 'missing' and set(wt) == {'kind'}:
            continue
        if (kind in ('file', 'symlink', 'other') and type(wt.get('mode')) is int
                and 0 <= wt['mode'] <= 0o7777 and
                ((kind == 'other' and set(wt) == {'kind', 'mode'}) or
                 (kind in ('file', 'symlink') and set(wt) == {'kind', 'mode', 'sha256'}
                  and digest(wt['sha256'], (64,))))):
            continue
        raise ValueError('invalid worktree')


def compare(old, new):
    a, b = old['entries'], new['entries']
    incomplete = {k for k in a.keys() | b.keys() if any(
        'error' in entry.get('worktree', {}) or entry.get('worktree', {}).get('kind') == 'other'
        for entry in (a.get(k, {}), b.get(k, {})))}
    return {'incomplete_paths': sorted(incomplete),
            'identity_changed': any(old.get(k) != new.get(k) for k in ('root', 'head', 'branch')),
            'unchanged_preexisting': sorted(k for k in a.keys() & b.keys() if a[k] == b[k] and k not in incomplete),
            'drifted_preexisting': sorted(k for k in a.keys() & b.keys() if a[k] != b[k] and k not in incomplete),
            'no_longer_dirty': sorted(a.keys() - b.keys()),
            'new_dirty': sorted(b.keys() - a.keys())}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', default='.')
    parser.add_argument('--compare', help='previous JSON snapshot; read only')
    args = parser.parse_args()
    try:
        current = snapshot(args.repo)
        if args.compare:
            with open(args.compare, encoding='utf-8') as f:
                old = json.load(f)
            validate(old)
            current['comparison'] = compare(old, current)
        json.dump(current, sys.stdout, ensure_ascii=True, indent=2)
        print()
    except (EvidenceUnavailable, OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError) as exc:
        reason = str(exc) if isinstance(exc, EvidenceUnavailable) else 'No complete Git comparison is available.'
        print(json.dumps({'error': 'evidence unavailable', 'detail': type(exc).__name__,
                          'limitations': [reason]}))
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
