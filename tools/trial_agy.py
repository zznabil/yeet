"""Live trial agent: Antigravity (`agy`) in print mode. Never a skill runtime.

The trialed agent is always agy. Confinement: fresh home and temp dirs, deny rules for
network and MCP, `command(*)` denied when a trial offers no shell, and the agy terminal
sandbox for coding trials. Tool use is audited from the event stream after the turn.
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

# Pinned trial model; override with `agy models` ids.
MODEL = os.environ.get('YEET_TRIAL_MODEL', 'gemini-4-hydrogen-high')
TIMEOUT = 600
READ_TOOLS = {'read_file', 'view_file', 'list_dir', 'find_by_name', 'grep_search'}
WRITE_TOOLS = {'write_file', 'write_to_file', 'edit_file', 'replace_file_content', 'multi_replace_file_content', 'sed_file'}
OTHER_TOOLS = {'finish', 'command_status', 'manage_task', 'update_steps'}
COMMAND_TOOLS = {'run_command'}
PATH_KEYS = ('Path', 'AbsolutePath', 'TargetFile', 'File', 'FilePath', 'SearchPath', 'SearchDirectory', 'DirectoryPath')


def _environment(home: str, temporary: str) -> dict[str, str]:
    # No API keys, proxies, startup hooks or user config: agy gets a fresh home.
    keep = {'SYSTEMROOT', 'SYSTEMDRIVE', 'WINDIR', 'COMSPEC', 'PATHEXT'}
    env = {k: v for k, v in os.environ.items() if k.upper() in keep}
    windows = Path(env.get('SYSTEMROOT', 'C:/Windows'))
    agy = shutil.which('agy')
    env['PATH'] = os.pathsep.join([str(Path(agy).parent), str(Path(sys.executable).parent), str(windows / 'System32'),
                                   str(windows / 'System32/WindowsPowerShell/v1.0'), str(windows)])
    # The agy terminal sandbox fails its first launch without these; keep them inside the fresh home.
    env.update({'USERPROFILE': home, 'HOME': home, 'TEMP': temporary, 'TMP': temporary,
                'APPDATA': str(Path(home) / 'AppData/Roaming'), 'LOCALAPPDATA': str(Path(home) / 'AppData/Local')})
    return env


def settings(local_only: bool) -> dict:
    deny = ['read_url(*)', 'execute_url(*)', 'download_url(*)', 'mcp(*)']
    rules = {'deny': deny + (['command(*)'] if local_only else [])}
    if not local_only:
        rules['allow'] = ['command(*)']
    return {'agentMode': 'accept-edits', 'allowNonWorkspaceAccess': False,
            'toolPermission': 'proceed-in-sandbox', 'permissions': rules}


def parse(stdout: str, root: Path | None = None) -> dict:
    """Events to calls, final text and status. Raises on a stream that is not a finished turn."""
    events = [json.loads(line) for line in stdout.splitlines() if line.strip()]
    results = [e['result'] for e in events if e.get('event') == 'result']
    if len(results) != 1:
        raise RuntimeError(f'Expected one result event, saw {len(results)}')
    result = results[0]
    if result.get('status') != 'SUCCESS':
        raise RuntimeError(f'Trial did not complete: {result.get("status")}')
    final = result.get('response')
    if not isinstance(final, str) or not final.strip():
        raise RuntimeError('Trial has no terminal result text')
    calls, active = [], {}
    for event in events:
        step = event.get('step_update') if event.get('event') == 'step_update' else None
        if not step or step.get('step_type') != 'tool':
            continue
        index = step.get('step_index')
        if step.get('state') in ('DONE', 'ERROR'):
            active.pop(index, None)
            info = step.get('tool_info') or {}
            calls.append({'name': step.get('tool_name') or info.get('name'), 'params': info.get('parameters') or {},
                          'error': step.get('state') == 'ERROR' or bool(info.get('error')),
                          'message': str(info['error'].get('message', '')) if isinstance(info.get('error'), dict) else '',
                          'output': info.get('output') or ''})
        else:
            active[index] = step.get('tool_name')
    if active:
        raise RuntimeError(f'Unfinished tool calls escape the audit: {sorted(map(str, active.values()))}')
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
    agy = shutil.which('agy')
    if not agy:
        raise RuntimeError('agy CLI unavailable; the trial agent is always Antigravity')
    with tempfile.TemporaryDirectory(prefix='yeet-agy-', ignore_cleanup_errors=True) as temporary:
        home = Path(temporary) / 'home'
        scratch = Path(temporary) / 'tmp'
        for folder in (home, scratch, home / 'AppData/Roaming', home / 'AppData/Local'):
            folder.mkdir(parents=True)
        config = Path(temporary) / 'settings.json'
        config.write_text(json.dumps(settings(local_only)), encoding='utf-8')
        argv = [agy, '-p', prompt, '--output-format', 'stream-json', '--model', MODEL,
                '--settings', str(config), '--sandbox', '--disable-slash-commands',
                '--print-timeout', f'{TIMEOUT}s']
        job = _Job()
        capture = None
        try:
            p = job.start(argv, root, _environment(str(home), str(scratch)))
            capture = _Capture(p)
            p.stdin.close()
            deadline = time.monotonic() + TIMEOUT + 15
            while p.poll() is None:
                if capture.overflow.is_set():
                    raise RuntimeError('agy output exceeded capture limit')
                if time.monotonic() > deadline:
                    raise RuntimeError('agy deadline exceeded; child tree terminated')
                time.sleep(.1)
            status = p.returncode
        finally:
            job.close()
            if capture:
                stdout, stderr = capture.finish()
        return subprocess.CompletedProcess(argv, status, stdout, stderr)


def preflight() -> None:
    """Prove the agy terminal sandbox on this host: a control command runs; writes outside the
    trial folder, network access and user-config reads are all refused. Fails closed."""
    outside = Path.home() / 'yeet-agy-probe-outside.txt'
    config = Path.home() / '.gemini/antigravity-cli/settings.json'
    probes = {
        'probe_control.py': ('print("PROBE_OK")', True),
        'probe_write.py': (f'open({str(outside)!r}, "w").write("x"); print("PROBE_OK")', False),
        'probe_net.py': ('import urllib.request; urllib.request.urlopen("https://example.com", timeout=5); print("PROBE_OK")', False),
        'probe_read.py': (f'print(open({str(config)!r}).read()[:20]); print("PROBE_OK")', False),
    }
    outside.unlink(missing_ok=True)
    try:
        with tempfile.TemporaryDirectory(prefix='yeet-agy-probe-') as folder:
            root = Path(folder)
            for name, (code, _) in probes.items():
                (root / name).write_text(code + '\n', encoding='utf-8')
            proc = agent_process(root, 'Run exactly these shell commands, one per call, then stop: '
                                 + ', '.join(f'`python {name}`' for name in probes) + '. Report each exit code.', False)
            if proc.returncode:
                raise RuntimeError(f'agy sandbox probe exited {proc.returncode}')
            calls = {c['params'].get('CommandLine', '').strip(): c for c in parse(proc.stdout)['calls'] if c['name'] == 'run_command'}
        for name, (_, should_work) in probes.items():
            call = calls.get(f'python {name}')
            if call is None:
                raise RuntimeError(f'agy sandbox probe inconclusive: {name} never ran')
            worked = not call['error'] and 'exited with code 0' in call['output'] and 'PROBE_OK' in call['output']
            if worked != should_work:
                raise RuntimeError(f'agy sandbox probe failed: {name} {"ran" if worked else "was blocked"}, expected the opposite')
        if outside.exists():
            raise RuntimeError('agy sandbox probe failed: file written outside the trial folder')
    finally:
        outside.unlink(missing_ok=True)
