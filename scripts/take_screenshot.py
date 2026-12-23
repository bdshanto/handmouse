"""Takes docs/images/app.png: the real window, showing a made-up hand instead of a camera picture.

No camera is used, so the picture never shows a person. Run on Windows from the repository
root, with nothing covering the top-left of the main screen: python scripts/take_screenshot.py
"""

from __future__ import annotations

import ctypes
import os
import sys
import tempfile
import time
import tkinter as tk
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "tests")]
os.environ["LOCALAPPDATA"] = tempfile.mkdtemp()  # default settings; the user's stay untouched

import hands  # noqa: E402
import numpy as np  # noqa: E402
from PIL import ImageGrab  # noqa: E402

from handmouse import app as window  # noqa: E402
from handmouse.tracker import draw_preview  # noqa: E402

OUT = ROOT / "docs" / "images" / "app.png"
DWMWA_EXTENDED_FRAME_BOUNDS = 9  # the window without its invisible resize border


class _Rect(ctypes.Structure):
    _fields_ = [(name, ctypes.c_long) for name in ("left", "top", "right", "bottom")]


def window_bounds(root: tk.Tk) -> tuple[int, int, int, int]:
    rect = _Rect()
    ctypes.windll.dwmapi.DwmGetWindowAttribute(
        int(root.wm_frame(), 16),
        DWMWA_EXTENDED_FRAME_BOUNDS,
        ctypes.byref(rect),
        ctypes.sizeof(rect),
    )
    return rect.left, rect.top, rect.right, rect.bottom


def main() -> None:
    if sys.platform != "win32":
        raise SystemExit("The screenshot needs Windows.")
    ctypes.windll.shcore.SetProcessDpiAwareness(1)  # as the app does, for sharp text
    window.camera_names = lambda: ["Integrated Camera", "USB Webcam"]
    root = tk.Tk()
    app = window.App(root)
    root.geometry("+40+40")

    # The preview as the app draws it, of a made-up open hand on a plain dark picture.
    frame = np.full((480, 640, 3), 38, np.uint8)
    # Larger than the test hand, around the middle of the picture, so it is easy to see.
    hand = [(0.5 + (x - 0.47) * 1.5, 0.5 + (y - 0.62) * 1.5) for x, y in hands.OPEN]
    app._photo = tk.PhotoImage(data=draw_preview(frame, hand, 1.0, True))
    app.preview.configure(image=app._photo)
    app.start_button.configure(text="Stop")
    app.control_button.configure(state="normal", text="Turn mouse control off")
    app.status.set("Mouse control ON: moving")

    root.lift()
    root.attributes("-topmost", True)
    root.focus_force()  # an active window has the coloured title bar
    end = time.monotonic() + 1.5  # let the window draw fully
    while time.monotonic() < end:
        root.update()
        time.sleep(0.02)
    picture = ImageGrab.grab(bbox=window_bounds(root), all_screens=True)
    root.destroy()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    picture.save(OUT, optimize=True)
    print(f"Saved {OUT} ({picture.width} x {picture.height})")


if __name__ == "__main__":
    main()
