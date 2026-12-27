"""Keep a stray click in the launcher window from freezing Audio Lab.

Windows consoles have "QuickEdit": clicking inside the window starts a text selection and
blocks the program at its next print until Esc is pressed. We turn it off for our window only.
Only the standard library is used, so this can run before the slow imports.
"""

from __future__ import annotations

import sys

STD_INPUT_HANDLE = -10
ENABLE_QUICK_EDIT_MODE = 0x0040
ENABLE_EXTENDED_FLAGS = 0x0080  # must be set for the QuickEdit bit to take effect


def without_quick_edit(mode: int) -> int:
    return (mode & ~ENABLE_QUICK_EDIT_MODE) | ENABLE_EXTENDED_FLAGS


def disable_quick_edit() -> bool:
    """True if QuickEdit is now off; False when there is no Windows console (never raises)."""
    if sys.platform != "win32":
        return False
    import ctypes
    from ctypes import wintypes

    try:
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        k32.GetStdHandle.restype = wintypes.HANDLE
        k32.GetConsoleMode.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
        k32.SetConsoleMode.argtypes = [wintypes.HANDLE, wintypes.DWORD]
        handle = k32.GetStdHandle(STD_INPUT_HANDLE)
        mode = wintypes.DWORD()
        if not k32.GetConsoleMode(handle, ctypes.byref(mode)):
            return False  # input is redirected: no console window to protect
        return bool(k32.SetConsoleMode(handle, without_quick_edit(mode.value)))
    except (OSError, AttributeError):
        return False
