"""Sends mouse and shortcut input to Windows through the SendInput API."""

from __future__ import annotations

import ctypes
import sys

INPUT_MOUSE, INPUT_KEYBOARD = 0, 1
MOVE, LEFT_DOWN, LEFT_UP = 0x0001, 0x0002, 0x0004
RIGHT_DOWN, RIGHT_UP = 0x0008, 0x0010
MIDDLE_DOWN, MIDDLE_UP = 0x0020, 0x0040
WHEEL, HWHEEL, ABSOLUTE = 0x0800, 0x1000, 0x8000
WHEEL_DELTA = 120

KEY_EXTENDED, KEY_UP = 0x0001, 0x0002
VK_TAB, VK_SHIFT, VK_CONTROL, VK_MENU = 0x09, 0x10, 0x11, 0x12  # VK_MENU is Alt
VK_LEFT, VK_RIGHT, VK_LWIN = 0x25, 0x27, 0x5B
VK_D, VK_H, VK_N, VK_S = 0x44, 0x48, 0x4E, 0x53
VK_VOLUME_DOWN, VK_VOLUME_UP = 0xAE, 0xAF
VK_MEDIA_NEXT_TRACK, VK_MEDIA_PREV_TRACK = 0xB0, 0xB1
EXTENDED_KEYS = {
    VK_LEFT,
    VK_RIGHT,
    VK_LWIN,
    VK_VOLUME_DOWN,
    VK_VOLUME_UP,
    VK_MEDIA_NEXT_TRACK,
    VK_MEDIA_PREV_TRACK,
}


class _MouseInput(ctypes.Structure):
    _fields_ = [
        ("dx", ctypes.c_int32),
        ("dy", ctypes.c_int32),
        ("mouseData", ctypes.c_uint32),
        ("dwFlags", ctypes.c_uint32),
        ("time", ctypes.c_uint32),
        ("dwExtraInfo", ctypes.c_size_t),
    ]


class _KeyInput(ctypes.Structure):
    _fields_ = [
        ("wVk", ctypes.c_uint16),
        ("wScan", ctypes.c_uint16),
        ("dwFlags", ctypes.c_uint32),
        ("time", ctypes.c_uint32),
        ("dwExtraInfo", ctypes.c_size_t),
    ]


class _InputUnion(ctypes.Union):
    _fields_ = [("mi", _MouseInput), ("ki", _KeyInput)]


class _Input(ctypes.Structure):
    _anonymous_ = ("data",)
    _fields_ = [("type", ctypes.c_uint32), ("data", _InputUnion)]


class _Point(ctypes.Structure):
    _fields_ = [("x", ctypes.c_int32), ("y", ctypes.c_int32)]


def mouse_event(flags: int, dx: int = 0, dy: int = 0, data: int = 0) -> _Input:
    return _Input(INPUT_MOUSE, _InputUnion(mi=_MouseInput(dx, dy, data & 0xFFFFFFFF, flags, 0, 0)))


def key_event(key: int, up: bool = False) -> _Input:
    flags = (KEY_EXTENDED if key in EXTENDED_KEYS else 0) | (KEY_UP if up else 0)
    return _Input(INPUT_KEYBOARD, _InputUnion(ki=_KeyInput(key, 0, flags, 0, 0)))


def shortcut(*keys: int) -> list[_Input]:
    """Press the keys in order, then let go in reverse, so none stays down."""
    return [key_event(key) for key in keys] + [key_event(key, up=True) for key in reversed(keys)]


class WholeSteps:
    """Adds up small amounts and hands them out in whole steps."""

    def __init__(self, step: int) -> None:
        self._step = step
        self._rest = 0.0

    def add(self, amount: float) -> int:
        self._rest += amount
        whole = int(self._rest / self._step) * self._step
        self._rest -= whole
        return whole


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
        self._user32.GetCursorPos.argtypes = (ctypes.POINTER(_Point),)
        self._wheel, self._sideways = WholeSteps(1), WholeSteps(1)
        self._zoom = WholeSteps(WHEEL_DELTA)  # many apps zoom once per event, however small

    def _send(self, *events: _Input) -> None:
        # Windows drops input aimed at an elevated window. That is not an app error, so carry on.
        self._user32.SendInput(len(events), (_Input * len(events))(*events), ctypes.sizeof(_Input))

    def position(self) -> tuple[float, float] | None:
        point = _Point()
        if not self._user32.GetCursorPos(ctypes.byref(point)):
            return None
        width, height = (self._user32.GetSystemMetrics(i) for i in (0, 1))
        return point.x / max(width, 1), point.y / max(height, 1)

    def move(self, x: float, y: float) -> None:
        self._send(mouse_event(MOVE | ABSOLUTE, round(x * 65535), round(y * 65535)))

    def left_down(self) -> None:
        self._send(mouse_event(LEFT_DOWN))

    def left_up(self) -> None:
        self._send(mouse_event(LEFT_UP))

    def right_click(self) -> None:
        self._send(mouse_event(RIGHT_DOWN), mouse_event(RIGHT_UP))

    def middle_click(self) -> None:
        self._send(mouse_event(MIDDLE_DOWN), mouse_event(MIDDLE_UP))

    def scroll(self, notches: float) -> None:
        if amount := self._wheel.add(notches * WHEEL_DELTA):
            self._send(mouse_event(WHEEL, data=amount))

    def scroll_sideways(self, notches: float) -> None:
        if amount := self._sideways.add(notches * WHEEL_DELTA):
            self._send(mouse_event(HWHEEL, data=amount))

    def zoom(self, notches: float) -> None:
        if amount := self._zoom.add(notches * WHEEL_DELTA):
            self._send(
                key_event(VK_CONTROL),
                mouse_event(WHEEL, data=amount),
                key_event(VK_CONTROL, up=True),
            )

    def task_view(self) -> None:
        self._send(*shortcut(VK_LWIN, VK_TAB))

    def show_desktop(self) -> None:
        self._send(*shortcut(VK_LWIN, VK_D))

    def switch_desktop(self, forward: bool) -> None:
        self._send(*shortcut(VK_CONTROL, VK_LWIN, VK_RIGHT if forward else VK_LEFT))

    def search(self) -> None:
        self._send(*shortcut(VK_LWIN, VK_S))

    def notifications(self) -> None:
        self._send(*shortcut(VK_LWIN, VK_N))

    def change_track(self, forward: bool) -> None:
        self._send(*shortcut(VK_MEDIA_NEXT_TRACK if forward else VK_MEDIA_PREV_TRACK))

    def change_volume(self, up: bool) -> None:
        """One step is 2% in Windows."""
        self._send(*shortcut(VK_VOLUME_UP if up else VK_VOLUME_DOWN))

    def switch_app(self, forward: bool) -> None:
        """Step through the Alt+Tab switcher. Alt stays down until :meth:`finish_switch`."""
        keys = (VK_TAB,) if forward else (VK_SHIFT, VK_TAB)
        self._send(key_event(VK_MENU), *shortcut(*keys))

    def finish_switch(self) -> None:
        self._send(key_event(VK_MENU, up=True))


def hotkey_down() -> bool:
    """True while Ctrl+Alt+H is held, whichever window is in front."""
    if sys.platform != "win32":
        return False
    state = ctypes.windll.user32.GetAsyncKeyState
    return all(state(key) & 0x8000 for key in (VK_CONTROL, VK_MENU, VK_H))
