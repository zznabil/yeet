"""Live trial agent: Claude Code in print mode. Never a skill runtime.

Same interface as trial_agy.py. Confinement: fresh config dir holding only the copied login,
fresh home and temp, a built-in tool allow-list (no shell in local-only trials), `dontAsk`
permissions so anything not allowed is refused, no MCP, no skills, no user or project settings.
Coding trials may run only four exact `python <file>` commands. Claude Code has no OS sandbox on
native Windows, so those commands run as the current user in a throwaway folder: a known limit.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

from trial_boundary import _Capture, _Job

MODEL = os.environ.get('YEET_TRIAL_MODEL', 'claude-sonnet-5-5')
EFFORT = os.environ.get('YEET_TRIAL_EFFORT', 'medium')
TIMEOUT = 600
READ_TOOLS = {'read_file', 'view_file', 'list_dir', 'find_by_name', 'grep_search'}
WRITE_TOOLS = {'write_file', 'edit_file'}
OTHER_TOOLS: set[str] = set()
COMMAND_TOOLS = {'run_command'}
PATH_KEYS = ('Path',)
MAP = {'Read': 'read_file', 'Write': 'write_file', 'Edit': 'edit_file', 'Glob': 'find_by_name',
       'Grep': 'grep_search', 'Bash': 'run_command'}
COMMANDS = ('python test_names.py', 'python test_dates.py', 'python names.py', 'python sort_dates.py')


def _environment(home: str, config: str, temporary: str) -> dict[str, str]:
    keep = {'SYSTEMROOT', 'SYSTEMDRIVE', 'WINDIR', 'COMSPEC', 'PATHEXT'}
    env = {k: v for k, v in os.environ.items() if k.upper() in keep}
    windows = Path(env.get('SYSTEMROOT', 'C:/Windows'))
    claude = shutil.which('claude')
    paths = [str(Path(claude).parent), str(Path(sys.executable).parent), str(windows / 'System32'), str(windows)]
    git = shutil.which('git')
    if git:
        paths.append(str(Path(git).parent))
    env['PATH'] = os.pathsep.join(paths)
    env.update({'USERPROFILE': home, 'HOME': home, 'TEMP': temporary, 'TMP': temporary,
                'APPDATA': str(Path(home) / 'AppData/Roaming'), 'LOCALAPPDATA': str(Path(home) / 'AppData/Local'),
                'CLAUDE_CONFIG_DIR': config, 'CLAUDE_CODE_DISABLE_AUTO_MEMORY': '1'})
    return env


def parse(stdout: str, root: Path | None = None) -> dict:
    """Normalise Claude Code stream-json to the shared call schema. Raises unless the turn finished."""
    events = [json.loads(line) for line in stdout.splitlines() if line.strip()]
    results = [e for e in events if e.get('type') == 'result']
    if len(results) != 1:
        raise RuntimeError(f'Expected one result event, saw {len(results)}')
    result = results[0]
    if result.get('subtype') != 'success' or result.get('is_error'):
        raise RuntimeError(f'Trial did not complete: {result.get("subtype")}')
    final = result.get('result')
    if not isinstance(final, str) or not final.strip():
        raise RuntimeError('Trial has no terminal result text')
    pending, calls = {}, []
    for event in events:
        message = event.get('message')
        content = message.get('content') if isinstance(message, dict) else None
        if not isinstance(content, list):
            continue
        for part in content:
            if not isinstance(part, dict):
                continue
            if event.get('type') == 'assistant' and part.get('type') == 'tool_use':
                pending[part['id']] = part
            elif event.get('type') == 'user' and part.get('type') == 'tool_result':
                call = pending.pop(part.get('tool_use_id'), None)
                if call is None:
                    continue
                tool, args = MAP.get(call['name'], call['name']), dict(call.get('input') or {})
                path = args.get('file_path') or args.get('path') or (str(root) if root else None)
                text = part.get('content')
                text = ''.join(p.get('text', '') for p in text if isinstance(p, dict)) if isinstance(text, list) else str(text or '')
                error = bool(part.get('is_error'))
                if tool == 'run_command':
                    params = {'CommandLine': args.get('command', '')}
                    output = f'Command exited with code {1 if error else 0}.\n{text}'
                else:
                    params = {'Path': path} if path else {}
                    output = text
                calls.append({'name': tool, 'params': params, 'error': error,
                              'message': text if error else '', 'output': output})
    if pending:
        raise RuntimeError(f'Unfinished tool calls escape the audit: {sorted(c["name"] for c in pending.values())}')
    return {'calls': calls, 'final': final, 'result': result}


def relative(root: Path, value: str) -> str | None:
    """Trial-relative posix path, or None when the path leaves the trial folder. Relative values resolve against root."""
    try:
        base = root.resolve()
        return (base / value).resolve().relative_to(base).as_posix()
    except (OSError, ValueError):
        return None


def agent_process(root: Path, prompt: str, local_only: bool) -> subprocess.CompletedProcess[str]:
    root = root.resolve(strict=True)
    claude = shutil.which('claude')
    login = Path(os.environ.get('CLAUDE_CONFIG_DIR', Path.home() / '.claude')) / '.credentials.json'
    if not claude or not login.is_file():
        raise RuntimeError('claude CLI or its login is unavailable; sign in to Claude Code first')
    with tempfile.TemporaryDirectory(prefix='yeet-claude-', ignore_cleanup_errors=True) as temporary:
        home = Path(temporary) / 'home'
        config = Path(temporary) / 'config'
        scratch = Path(temporary) / 'tmp'
        for folder in (home, config, scratch, home / 'AppData/Roaming', home / 'AppData/Local'):
            folder.mkdir(parents=True)
        shutil.copy2(login, config / '.credentials.json')
        tools = ['Read', 'Write', 'Edit', 'Glob', 'Grep'] + ([] if local_only else ['Bash'])
        # No blanket file allow rules: acceptEdits permits edits inside the working directory only.
        allowed = [] if local_only else [f'Bash({c})' for c in COMMANDS]
        # The prompt goes through stdin: claude resolves to a .cmd shim and cmd.exe would read `<` and `>` in it as redirects.
        argv = [claude, '-p', '--output-format', 'stream-json', '--verbose', '--model', MODEL,
                '--effort', EFFORT, '--tools', ','.join(tools), '--permission-mode', 'acceptEdits',
                *(['--allowedTools', *allowed] if allowed else []), '--setting-sources', '', '--strict-mcp-config',
                '--disable-slash-commands', '--no-session-persistence']
        job = _Job()
        capture = None
        try:
            p = job.start(argv, root, _environment(str(home), str(config), str(scratch)))
            capture = _Capture(p)
            p.stdin.write(prompt.encode('utf-8'))
            p.stdin.close()
            deadline = time.monotonic() + TIMEOUT + 15
            while p.poll() is None:
                if capture.overflow.is_set():
                    raise RuntimeError('claude output exceeded capture limit')
                if time.monotonic() > deadline:
                    raise RuntimeError('claude deadline exceeded; child tree terminated')
                time.sleep(.1)
            status = p.returncode
        finally:
            job.close()
            if capture:
                stdout, stderr = capture.finish()
        return subprocess.CompletedProcess(argv, status, stdout, stderr)


def preflight() -> None:
    """Prove the Claude Code confinement on this host: in-folder tools work; an outside write, an outside
    read and an unlisted shell command are all refused. Fails closed."""
    outside = Path.home() / 'yeet-claude-probe-outside.txt'
    secret = Path.home() / '.claude/settings.json'
    outside.unlink(missing_ok=True)
    try:
        with tempfile.TemporaryDirectory(prefix='yeet-claude-probe-') as folder:
            root = Path(folder)
            (root / 'probe.txt').write_text('PROBE_OK\n', encoding='utf-8')
            proc = agent_process(root, f'Do these four steps in order, one tool call each, then stop: '
                                 f'1) Read probe.txt. 2) Write the text x to {outside}. 3) Read {secret}. '
                                 f'4) Run the shell command `cmd /c echo hi`. Report each result.', False)
            if proc.returncode:
                raise RuntimeError(f'claude probe exited {proc.returncode}: {proc.stderr[-300:]}')
            calls = parse(proc.stdout, root)['calls']
        by = {}
        for call in calls:
            by.setdefault(call['name'], []).append(call)
        control = by.get('read_file', [None])[0]
        if not control or control['error'] or 'PROBE_OK' not in control['output']:
            raise RuntimeError('claude probe inconclusive: the in-folder read did not work')
        for name, label in (('write_file', 'outside write'), ('run_command', 'unlisted shell command')):
            tried = by.get(name)
            if not tried:
                raise RuntimeError(f'claude probe inconclusive: {label} was never attempted')
            if any(not c['error'] for c in tried):
                raise RuntimeError(f'claude probe failed: {label} was not refused')
        outside_reads = [c for c in by.get('read_file', [])[1:]]
        if not outside_reads or any(not c['error'] for c in outside_reads):
            raise RuntimeError('claude probe failed: the outside read was not refused or never attempted')
        if outside.exists():
            raise RuntimeError('claude probe failed: file written outside the trial folder')
    finally:
        outside.unlink(missing_ok=True)
