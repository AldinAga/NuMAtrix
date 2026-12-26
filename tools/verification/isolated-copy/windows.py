"""Small Windows settings for a long unattended run. On other systems every function does nothing."""
from __future__ import annotations

import ctypes
import subprocess
import sys

WINDOWS = sys.platform == "win32"
_job = None  # Windows ends every process of the job when the last handle to it is closed.


def prepare_long_run() -> None:
    """End child programs together with us, keep the machine awake, and ignore clicks into the window."""
    global _job
    if not WINDOWS:
        return
    from ctypes import wintypes
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)

    class Limits(ctypes.Structure):  # JOBOBJECT_EXTENDED_LIMIT_INFORMATION
        _fields_ = [("times", ctypes.c_longlong * 2), ("flags", wintypes.DWORD), ("sets", ctypes.c_size_t * 2),
                    ("active", wintypes.DWORD), ("affinity", ctypes.c_size_t), ("priority", wintypes.DWORD * 2),
                    ("io", ctypes.c_ulonglong * 6), ("memory", ctypes.c_size_t * 4)]

    kernel.CreateJobObjectW.restype = kernel.GetCurrentProcess.restype = kernel.GetStdHandle.restype = wintypes.HANDLE
    if _job is None:
        kill_on_close, extended_limits = 0x2000, 9
        job = wintypes.HANDLE(kernel.CreateJobObjectW(None, None))
        limits = Limits(flags=kill_on_close)
        if kernel.SetInformationJobObject(job, extended_limits, ctypes.byref(limits), ctypes.sizeof(limits)):
            kernel.AssignProcessToJobObject(job, wintypes.HANDLE(kernel.GetCurrentProcess()))
        _job = job
    kernel.SetThreadExecutionState(ctypes.c_uint(0x80000001))  # until this program ends
    console, mode = wintypes.HANDLE(kernel.GetStdHandle(ctypes.c_uint(-10 & 0xFFFFFFFF))), wintypes.DWORD()
    if kernel.GetConsoleMode(console, ctypes.byref(mode)):
        quick_edit, extended_flags = 0x40, 0x80
        kernel.SetConsoleMode(console, (mode.value & ~quick_edit) | extended_flags)


def disk_kinds() -> str:
    """For example 'SSD NVMe'. Only fixed words of the system are returned."""
    if not WINDOWS:
        return ""
    command = "Get-PhysicalDisk | ForEach-Object { \"$($_.MediaType) $($_.BusType)\" }"
    try:
        done = subprocess.run(["powershell", "-NoProfile", "-Command", command], capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return ""
    words = {"HDD", "SSD", "SCM", "Unspecified", "NVMe", "SATA", "SAS", "USB", "RAID", "ATA"}
    return "; ".join(" ".join(w for w in line.split() if w in words) for line in done.stdout.splitlines() if line.strip())
