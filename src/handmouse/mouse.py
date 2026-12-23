"""Sends mouse input to Windows through the SendInput API."""

from __future__ import annotations

import ctypes
import sys

INPUT_MOUSE = 0
MOVE, LEFT_DOWN, LEFT_UP = 0x0001, 0x0002, 0x0004
RIGHT_DOWN, RIGHT_UP = 0x0008, 0x0010
WHEEL, ABSOLUTE = 0x0800, 0x8000
WHEEL_DELTA = 120

VK_CONTROL, VK_MENU, VK_H = 0x11, 0x12, 0x48


class _MouseInput(ctypes.Structure):
    _fields_ = [
        ("dx", ctypes.c_int32),
        ("dy", ctypes.c_int32),
        ("mouseData", ctypes.c_uint32),
        ("dwFlags", ctypes.c_uint32),
        ("time", ctypes.c_uint32),
        ("dwExtraInfo", ctypes.c_size_t),
    ]


class _Input(ctypes.Structure):
    # MOUSEINPUT is the largest member of the Windows union, so it can stand in for it.
    _fields_ = [("type", ctypes.c_uint32), ("mi", _MouseInput)]


class WindowsMouse:
    """Positions are 0..1 across the primary screen."""

    def __init__(self) -> None:
        if sys.platform != "win32":
            raise OSError("HandMouse can only control the mouse on Windows")
        self._user32 = ctypes.WinDLL("user32", use_last_error=True)
        self._user32.SendInput.argtypes = (
            ctypes.c_uint32,
            ctypes.POINTER(_Input),
            ctypes.c_int,
        )
        self._user32.SendInput.restype = ctypes.c_uint32
        self._wheel = 0.0

    def _send(self, *events: tuple[int, int, int, int]) -> None:
        inputs = (_Input * len(events))(
            *(
                _Input(INPUT_MOUSE, _MouseInput(dx, dy, data & 0xFFFFFFFF, flags, 0, 0))
                for flags, dx, dy, data in events
            )
        )
        # Windows drops input aimed at an elevated window. That is not an app error, so carry on.
        self._user32.SendInput(len(events), inputs, ctypes.sizeof(_Input))

    def move(self, x: float, y: float) -> None:
        self._send((MOVE | ABSOLUTE, round(x * 65535), round(y * 65535), 0))

    def left_down(self) -> None:
        self._send((LEFT_DOWN, 0, 0, 0))

    def left_up(self) -> None:
        self._send((LEFT_UP, 0, 0, 0))

    def right_click(self) -> None:
        self._send((RIGHT_DOWN, 0, 0, 0), (RIGHT_UP, 0, 0, 0))

    def scroll(self, notches: float) -> None:
        self._wheel += notches * WHEEL_DELTA
        whole = int(self._wheel)
        if whole:
            self._wheel -= whole
            self._send((WHEEL, 0, 0, whole))


def hotkey_down() -> bool:
    """True while Ctrl+Alt+H is held, whichever window is in front."""
    if sys.platform != "win32":
        return False
    state = ctypes.windll.user32.GetAsyncKeyState
    return all(state(key) & 0x8000 for key in (VK_CONTROL, VK_MENU, VK_H))
