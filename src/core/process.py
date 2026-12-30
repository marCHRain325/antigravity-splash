from __future__ import annotations

import ctypes
import os
import subprocess
from ctypes import wintypes
from pathlib import Path
from typing import Any, Callable

_ERROR_ALREADY_EXISTS = 183
_DETACHED_PROCESS = getattr(subprocess, "DETACHED_PROCESS", 0x00000008)
_CREATE_NEW_PROCESS_GROUP = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0x00000200)


class SingleInstanceLock:
    """Win32 named mutex lock ensuring only one splash launcher runs at a time."""

    def __init__(self, name: str = "Local\\AntigravityGeminiSplashMutex") -> None:
        self.name = name
        self._handle: int | None = None
        self._kernel32: Any | None = None

    def acquire(self) -> bool:
        """Attempt to acquire the named mutex; fail-open on unexpected Win32 errors."""
        if self._handle is not None:
            return True
        if os.name != "nt" or not hasattr(ctypes, "WinDLL"):
            return True

        try:
            kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
            kernel32.CreateMutexW.argtypes = [wintypes.LPVOID, wintypes.BOOL, wintypes.LPCWSTR]
            kernel32.CreateMutexW.restype = wintypes.HANDLE
            kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
            kernel32.CloseHandle.restype = wintypes.BOOL

            ctypes.set_last_error(0)
            handle = kernel32.CreateMutexW(None, False, self.name)
            if not handle:
                return True

            if ctypes.get_last_error() == _ERROR_ALREADY_EXISTS:
                kernel32.CloseHandle(handle)
                return False

            self._handle = int(handle)
            self._kernel32 = kernel32
            return True
        except Exception:
            return True

    def release(self) -> None:
        """Release the mutex handle if held. Safe to call multiple times."""
        if self._handle is None:
            return
        handle = self._handle
        kernel32 = self._kernel32
        self._handle = None
        self._kernel32 = None
        if kernel32 is not None:
            try:
                kernel32.CloseHandle(handle)
            except Exception:
                pass

    def __enter__(self) -> bool:
        return self.acquire()

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        self.release()


def enumerate_antigravity_windows(
    title_substring: str = "Antigravity",
    exclude_pids: set[int] | None = None,
) -> set[int]:
    """Return visible top-level HWNDs matching title_substring, excluding given PIDs."""
    excluded = {os.getpid()} if exclude_pids is None else exclude_pids
    needle = title_substring.lower()
    windll = getattr(ctypes, "windll", None)
    user32 = getattr(windll, "user32", None)
    wnd_enum_proc = getattr(ctypes, "WINFUNCTYPE", None)
    if user32 is None or wnd_enum_proc is None:
        return set()

    found: set[int] = set()
    try:
        user32.IsWindowVisible.argtypes = [wintypes.HWND]
        user32.IsWindowVisible.restype = wintypes.BOOL
        user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
        user32.GetWindowThreadProcessId.restype = wintypes.DWORD
        user32.GetWindowTextLengthW.argtypes = [wintypes.HWND]
        user32.GetWindowTextLengthW.restype = ctypes.c_int
        user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
        user32.GetWindowTextW.restype = ctypes.c_int

        callback_type = wnd_enum_proc(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
        user32.EnumWindows.argtypes = [callback_type, wintypes.LPARAM]
        user32.EnumWindows.restype = wintypes.BOOL

        def _enum_callback(hwnd: int, _lparam: int) -> bool:
            if not user32.IsWindowVisible(hwnd):
                return True

            pid = wintypes.DWORD(0)
            user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            if pid.value in excluded:
                return True

            length = user32.GetWindowTextLengthW(hwnd)
            if length <= 0:
                return True

            buf = ctypes.create_unicode_buffer(length + 1)
            user32.GetWindowTextW(hwnd, buf, length + 1)
            if needle in buf.value.lower():
                found.add(int(hwnd))
            return True

        cb = callback_type(_enum_callback)
        user32.EnumWindows(cb, 0)
    except Exception:
        return set()

    return found


class WindowReadyWatcher:
    """Watches for a newly opened target window compared against a pre-launch baseline."""

    def __init__(self, enumerator: Callable[[], set[int]] | None = None) -> None:
        self._enumerator: Callable[[], set[int]] = enumerator or (
            lambda: enumerate_antigravity_windows(exclude_pids={os.getpid()})
        )
        self._baseline: set[int] = set()

    @property
    def already_running(self) -> bool:
        """Return True if at least one matching window was present at baseline snapshot."""
        return bool(self._baseline)

    def snapshot_existing_windows(self) -> set[int]:
        """Capture baseline visible target HWNDs before launching Antigravity.exe."""
        self._baseline = set(self._enumerator())
        return set(self._baseline)

    def is_ready(self) -> bool:
        """Return True when target was already open or a new matching window appears."""
        if self.already_running:
            return True
        current = set(self._enumerator())
        return bool(current - self._baseline)


def launch_antigravity(
    exe_path: Path,
    extra_args: list[str] | None = None,
    cwd: Path | None = None,
) -> subprocess.Popen[bytes] | None:
    """Spawn Antigravity.exe as a detached background process without blocking."""
    target = Path(exe_path)
    if not target.is_file():
        return None

    work_dir = cwd if (cwd is not None and Path(cwd).is_dir()) else target.parent
    cmd = [str(target), *(extra_args or [])]
    popen_kwargs: dict[str, Any] = {
        "cwd": str(work_dir),
        "stdin": subprocess.DEVNULL,
        "stdout": subprocess.DEVNULL,
        "stderr": subprocess.DEVNULL,
        "close_fds": True,
        "creationflags": _DETACHED_PROCESS | _CREATE_NEW_PROCESS_GROUP,
    }
    if any(k.upper() == "ELECTRON_RUN_AS_NODE" for k in os.environ):
        popen_kwargs["env"] = {
            k: v for k, v in os.environ.items() if k.upper() != "ELECTRON_RUN_AS_NODE"
        }

    try:
        return subprocess.Popen(cmd, **popen_kwargs)
    except OSError:
        return None
