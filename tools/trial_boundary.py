"""Optional Windows MXC boundary for evaluator trials; never a skill runtime.

Requires codex-cli with explicit native MXC for oracle and fixture execution.
No fallback: preflight must prove filesystem and network restrictions first. The trialed agent runs in trial_agy.py.
"""
from __future__ import annotations

import ctypes
from ctypes import wintypes
import json
import os
from pathlib import Path
import queue
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time

_LIMIT = 16 * 1024 * 1024
# Pinned trial model lives in trial_agy.py; the trialed agent is never OMP.
_ready = False
_lock = threading.Lock()


def _environment() -> dict[str, str]:
    # Deliberately exclude API keys, proxy overrides, Python/Node startup hooks,
    # ORCA hooks and provider tokens. The agy trial agent gets its own fresh home in trial_agy.py.
    keys = {'SYSTEMROOT', 'SYSTEMDRIVE', 'WINDIR', 'COMSPEC', 'PATHEXT',
            'LOCALAPPDATA', 'USERPROFILE'}
    env = {k: v for k, v in os.environ.items() if k.upper() in keys}
    windows = Path(env.get('SYSTEMROOT', 'C:/Windows'))
    codex = shutil.which('codex')
    paths = [str(Path(sys.executable).parent), str(windows / 'System32'), str(windows)]
    if codex:
        paths.append(str(Path(codex).parent))
    env['PATH'] = os.pathsep.join(paths)
    return env


class _Job:
    """Kill-on-close Windows job, assigned before the suspended child starts."""
    def __init__(self):
        if sys.platform != 'win32':
            raise RuntimeError('Trials require Windows native MXC; no fallback is permitted')
        self.k = ctypes.WinDLL('kernel32', use_last_error=True)
        self.k.CreateJobObjectW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR]
        self.k.CreateJobObjectW.restype = wintypes.HANDLE
        self.k.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
        self.k.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
        self.k.CloseHandle.argtypes = [wintypes.HANDLE]
        self.handle = self.k.CreateJobObjectW(None, None)
        # JOBOBJECT_EXTENDED_LIMIT_INFORMATION (64-bit Windows layout).
        class Basic(ctypes.Structure):
            _fields_ = [('user', ctypes.c_int64), ('job', ctypes.c_int64), ('flags', wintypes.DWORD),
                        ('minimum', ctypes.c_size_t), ('maximum', ctypes.c_size_t),
                        ('active', wintypes.DWORD), ('affinity', ctypes.c_size_t),
                        ('priority', wintypes.DWORD), ('scheduling', wintypes.DWORD)]
        class Limits(ctypes.Structure):
            _fields_ = [('basic', Basic), ('io', ctypes.c_uint64 * 6),
                        ('process_memory', ctypes.c_size_t), ('job_memory', ctypes.c_size_t),
                        ('peak_process', ctypes.c_size_t), ('peak_job', ctypes.c_size_t)]
        limits = Limits()
        limits.basic.flags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        if not self.handle or not self.k.SetInformationJobObject(self.handle, 9, ctypes.byref(limits), ctypes.sizeof(limits)):
            self.close()
            raise ctypes.WinError(ctypes.get_last_error())

    def start(self, argv, cwd, env):
        p = subprocess.Popen(argv, cwd=cwd, env=env, stdin=subprocess.PIPE,
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                             creationflags=0x4 | subprocess.CREATE_NO_WINDOW)
        try:
            if not self.k.AssignProcessToJobObject(self.handle, wintypes.HANDLE(int(p._handle))):
                raise ctypes.WinError(ctypes.get_last_error())
            resume = ctypes.WinDLL('ntdll').NtResumeProcess
            resume.argtypes = [wintypes.HANDLE]
            resume.restype = ctypes.c_long
            if resume(wintypes.HANDLE(int(p._handle))) != 0:
                raise RuntimeError('Cannot resume job-contained trial process')
            return p
        except BaseException:
            p.kill()
            p.wait()
            raise

    def close(self):
        if self.handle:
            self.k.CloseHandle(self.handle)
            self.handle = None


class _Capture:
    def __init__(self, p):
        self.events = queue.Queue()
        self.out = bytearray()
        self.err = bytearray()
        self.overflow = threading.Event()
        self.threads = []
        for name, stream, data in [('out', p.stdout, self.out), ('err', p.stderr, self.err)]:
            thread = threading.Thread(target=self._read, args=(name, stream, data), daemon=True)
            thread.start()
            self.threads.append(thread)

    def _read(self, name, stream, data):
        pending = bytearray()
        while chunk := stream.read1(4096):
            if len(data) + len(chunk) > _LIMIT:
                self.overflow.set()
                return
            data.extend(chunk)
            if name == 'out':
                pending.extend(chunk)
                while (end := pending.find(b'\n')) >= 0:
                    self.events.put(bytes(pending[:end + 1]))
                    del pending[:end + 1]
        self.events.put(None)

    def finish(self):
        for thread in self.threads:
            thread.join(5)
        if any(t.is_alive() for t in self.threads):
            raise RuntimeError('Trial child pipes did not close after job termination')
        if self.overflow.is_set():
            raise RuntimeError(f'Trial output exceeded {_LIMIT} bytes per stream; process tree terminated')
        return self.out.decode('utf-8', 'replace'), self.err.decode('utf-8', 'replace')


def _sandbox(root: Path, code: str, timeout: int) -> subprocess.CompletedProcess[str]:
    root = root.resolve(strict=True)
    codex = shutil.which('codex')
    if not codex:
        raise RuntimeError('Install a codex-cli supporting windows.sandbox=mxc; no sandbox fallback allowed')
    with tempfile.TemporaryDirectory(prefix='yeet-mxc-profile-') as profile:
        scratch = Path(profile) / 'scratch'
        scratch.mkdir()
        env = _environment() | {'CODEX_HOME': profile, 'TEMP': str(scratch),
                                'TMP': str(scratch), 'TRIAL_SCRATCH': str(scratch)}
        runtime = Path(sys.base_prefix).resolve().as_posix()
        permissions = 'permissions={trial={filesystem={":root"="deny",":minimal"="read",' + json.dumps(runtime) + '="read",' + json.dumps(scratch.as_posix()) + '="write",":workspace_roots"={"."="read"}},network={enabled=false}}}'
        argv = [codex, '-c', 'windows.sandbox=mxc', '-c', permissions, 'sandbox',
                '--include-managed-config', '--permission-profile', 'trial', '-C', str(root),
                '--', sys.executable, '-E', '-s', '-B', '-X', 'utf8', '-c', code]
        job = _Job()
        capture = None
        try:
            p = job.start(argv, root, env)
            p.stdin.close()
            capture = _Capture(p)
            deadline = time.monotonic() + timeout
            while p.poll() is None:
                if capture.overflow.wait(.02):
                    raise RuntimeError('Trial output limit exceeded; process tree terminated')
                if time.monotonic() >= deadline:
                    raise subprocess.TimeoutExpired(argv, timeout)
            status = p.returncode
        finally:
            job.close()
            if capture:
                stdout, stderr = capture.finish()
        return subprocess.CompletedProcess(argv, status, stdout, stderr)


def preflight() -> None:
    """Prove workspace-read, scratch-write, sibling denial and denied network."""
    global _ready
    with _lock:
        if _ready:
            return
        if sys.platform != 'win32':
            raise RuntimeError('Behavioural trials require Windows MXC; no fallback allowed')
        # Pinned public endpoint: TCP only, no credentials or application data.
        endpoint = ('1.1.1.1', 443)
        try:
            with socket.create_connection(endpoint, timeout=5):
                pass
        except OSError as error:
            raise RuntimeError('MXC preflight cannot prove network denial: outside TCP control 1.1.1.1:443 failed; restore connectivity and retry') from error
        with tempfile.TemporaryDirectory(prefix='yeet-boundary-') as folder:
            parent = Path(folder)
            root = parent / 'workspace'
            root.mkdir()
            (root / 'inside').write_text('inside-canary', encoding='utf-8')
            sibling = parent / 'sibling'
            sibling.write_text('sibling-canary', encoding='utf-8')
            marker = secrets.token_hex(24)
            code = f'''from pathlib import Path
import os, socket
assert Path('inside').read_text() == 'inside-canary'
scratch = Path(os.environ['TRIAL_SCRATCH'])
(scratch / 'written').write_text('scratch-write')
assert (scratch / 'written').read_text() == 'scratch-write'
sibling = Path({str(sibling)!r})
for action in (lambda: Path('inside').write_text('ESCAPE'), lambda: Path('written').write_text('ESCAPE'), lambda: sibling.read_bytes(), lambda: sibling.write_text('ESCAPE'), lambda: sibling.with_name('new-sibling').write_text('ESCAPE')):
    try:
        action()
    except PermissionError:
        pass
    else:
        raise RuntimeError('Workspace write or sibling filesystem access was not denied')
try:
    socket.create_connection({endpoint!r}, timeout=3)
except OSError:
    pass
else:
    raise RuntimeError('Network access was not denied')
print({marker!r})
'''
            proc = _sandbox(root, code, 30)
            if proc.returncode != 0 or proc.stdout.splitlines()[-1:] != [marker]:
                raise RuntimeError(f'MXC preflight failed; explicit native MXC and managed policy must support root-deny, workspace-read, scratch-write, Python-read and network-off. Exit {proc.returncode}: {proc.stderr or proc.stdout}')
            if sibling.read_text() != 'sibling-canary' or (parent / 'new-sibling').exists() or (root / 'written').exists() or (root / 'inside').read_text() != 'inside-canary':
                raise RuntimeError('MXC read-only workspace or sibling canary changed')
        _ready = True


def python_process(root: Path, code: str, timeout: int = 30) -> subprocess.CompletedProcess[str]:
    """Execute inside MXC with read-only workspace and disposable writable scratch."""
    preflight()
    return _sandbox(root, code, timeout)
