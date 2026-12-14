"""Persist native trial integrity evidence before grading; never run an agent."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path


def _digest(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(65536), b''):
            digest.update(chunk)
    return digest.hexdigest()


def _snapshot(root: Path, watched: dict[str, str]) -> dict:
    files = {}
    def failed(error):
        raise error
    if root.is_dir():
        for directory, _, names in os.walk(root, onerror=failed):
            for name in names:
                path = Path(directory) / name
                files[path.relative_to(root).as_posix()] = _digest(path)
    return {'captured_at': datetime.now(timezone.utc).isoformat(),
            'root': str(root), 'directory_present': root.is_dir(), 'files': files,
            'watched': {name: {'path': value, 'sha256': _digest(Path(value)) if Path(value).exists() else None}
                        for name, value in watched.items()}}


def _valid(snapshot: dict) -> bool:
    return snapshot['directory_present'] and bool(snapshot['files']) and bool(snapshot['watched']) and all(
        entry['sha256'] is not None for entry in snapshot['watched'].values())


def _baseline_shape(value) -> bool:
    if not isinstance(value, dict) or not isinstance(value.get('root'), str) or not Path(value['root']).is_absolute():
        return False
    if not isinstance(value.get('directory_present'), bool) or not isinstance(value.get('files'), dict):
        return False
    watched = value.get('watched')
    if not isinstance(watched, dict) or not watched:
        return False
    return all(isinstance(name, str) and isinstance(digest, str) for name, digest in value['files'].items()) and all(
        isinstance(name, str) and bool(name) and isinstance(entry, dict)
        and isinstance(entry.get('path'), str) and Path(entry['path']).is_absolute()
        and 'sha256' in entry and (entry['sha256'] is None or isinstance(entry['sha256'], str))
        for name, entry in watched.items())


def _save(output: Path, root: Path | None, watched: dict[str, str], value: dict) -> None:
    destination = output.resolve()
    if (root is not None and destination.is_relative_to(root)) or str(destination) in watched.values():
        raise ValueError('Evidence output must be outside monitored inputs')
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open('x', encoding='utf-8') as stream:
        json.dump(value, stream, indent=2)
        stream.write('\n')


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    capture = commands.add_parser('capture')
    capture.add_argument('root', type=Path)
    capture.add_argument('output', type=Path)
    capture.add_argument('--watch', action='append', default=[], metavar='LABEL=FILE')
    check = commands.add_parser('check')
    check.add_argument('before', type=Path)
    check.add_argument('output', type=Path)
    args = parser.parse_args()
    if args.command == 'capture':
        root = args.root.resolve()
        watched = {}
        for item in args.watch:
            label, separator, path = item.partition('=')
            if not label or not separator or not path or label in watched:
                parser.error('--watch requires a unique LABEL=FILE')
            watched[label] = str(Path(path).resolve())
        snapshot = _snapshot(root, watched)
        _save(args.output, root, watched, snapshot)
        return 0 if _valid(snapshot) else 1
    if args.output.resolve() == args.before.resolve():
        parser.error('Comparison output must differ from the baseline')
    problem = None
    try:
        before = json.loads(args.before.read_text(encoding='utf-8'))
    except FileNotFoundError:
        problem = 'missing_baseline'
    except (OSError, UnicodeError, json.JSONDecodeError):
        problem = 'invalid_baseline'
    else:
        if not _baseline_shape(before):
            problem = 'invalid_baseline'
    if problem is not None:
        _save(args.output, None, {}, {'before': None, 'after': None, 'unchanged': False,
                                    'fixture_unchanged': None, 'watched_unchanged': None,
                                    'error': problem})
        print('FAIL')
        return 1
    root = Path(before['root'])
    watched = {name: entry['path'] for name, entry in before['watched'].items()}
    before_valid = _valid(before)
    try:
        after = _snapshot(root, watched)
        after_valid = _valid(after)
        fixture_unchanged = before['directory_present'] and after['directory_present'] and bool(
            before['files']) and bool(after['files']) and all(
                before[key] == after[key] for key in ('root', 'files'))
        watched_unchanged = bool(before['watched']) and bool(after['watched']) and all(entry['sha256'] is not None
                                for snapshot in (before, after)
                                for entry in snapshot['watched'].values()) and before['watched'] == after['watched']
        report = {'before': before, 'after': after, 'before_valid': before_valid,
                  'after_valid': after_valid, 'fixture_unchanged': fixture_unchanged,
                  'watched_unchanged': watched_unchanged, 'unchanged': fixture_unchanged and watched_unchanged}
    except OSError as error:
        report = {'before': before, 'after': None, 'unchanged': False,
                  'fixture_unchanged': None, 'watched_unchanged': None, 'error': type(error).__name__}
    _save(args.output, root, watched, report)
    print('PASS' if report['unchanged'] else 'FAIL')
    return 0 if report['unchanged'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
