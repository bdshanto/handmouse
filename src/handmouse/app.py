"""The desktop window."""

from __future__ import annotations

import ctypes
import sys
import tkinter as tk
from collections.abc import Callable
from tkinter import messagebox, ttk
from typing import Any

from handmouse import __version__
from handmouse.cameras import camera_choices, camera_names
from handmouse.engine import Engine
from handmouse.model import download_model, find_model
from handmouse.mouse import WindowsMouse, hotkey_down
from handmouse.settings import LIMITS, Settings

HELP = (
    "Move open hand: move the cursor\n"
    "Fist: lift off, like lifting a finger\n"
    "Pinch thumb + index: click; hold: drag\n"
    "Pinch thumb + middle: right-click\n"
    "Pinch thumb + ring: middle-click;\n"
    "    hold, move up/down: zoom\n"
    "Index + middle up: scroll any direction\n"
    "Three fingers up, swipe:\n"
    "    left/right: switch apps\n"
    "    up: Task View, down: desktop\n"
    "    (or track and volume, see settings)\n"
    "Three fingers up, then open: Search\n"
    "Index + little finger up, swipe\n"
    "    left/right: switch virtual desktops\n"
    "Index + little finger up, then open:\n"
    "    Notification center\n"
    "Ctrl+Alt+H: mouse control on or off"
)
SLIDERS = (
    ("speed", "Speed"),
    ("smoothing", "Smoothing"),
    ("pinch", "Pinch sensitivity"),
    ("scroll_speed", "Scroll speed"),
)
CHECKBOXES = (
    ("touchpad_mode", "Touchpad mode (fist to reposition)"),
    ("natural_scroll", "Page follows my hand when scrolling"),
    ("gestures", "Swipes, zoom and middle-click"),
    ("taps", "Quick taps: Search and Notification center"),
    ("media_swipes", "Three-finger swipes change track and volume"),
    ("always_on_top", "Keep this window on top"),
)
TICK_MS = 30


def open_devices(camera_index: int, report: Callable[[str], None]) -> tuple[Any, Any]:
    """Runs on the engine thread. Loading MediaPipe takes seconds, so it is imported here."""
    model = find_model()
    if model is None:
        report("Downloading the hand model...")
        model = download_model()
    report("Loading hand tracking...")
    from handmouse.tracker import Camera, HandTracker

    tracker = HandTracker(model)
    try:
        report("Opening the camera...")
        return Camera(camera_index), tracker
    except Exception:
        tracker.close()
        raise


def draw(*args: Any) -> bytes:
    from handmouse.tracker import draw_preview

    return draw_preview(*args)


class App:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.settings = Settings.load()
        self.engine: Engine | None = None
        self._photo: tk.PhotoImage | None = None
        self._hotkey_was_down = False

        root.title(f"HandMouse {__version__}")
        root.resizable(False, False)
        root.protocol("WM_DELETE_WINDOW", self.close)

        body = ttk.Frame(root, padding=12)
        body.grid()
        # A tk.Label is sized in text units until it has an image, so give it a blank one.
        self._blank = tk.PhotoImage(width=480, height=360)
        self.preview = tk.Label(body, image=self._blank, background="#202020")
        self.preview.grid(row=0, column=0, rowspan=2, padx=(0, 12), sticky="n")

        side = ttk.Frame(body)
        side.grid(row=0, column=1, sticky="n")
        self._build_settings(side)
        ttk.Label(body, text=HELP, justify="left").grid(row=1, column=1, sticky="sw", pady=(12, 0))

        bottom = ttk.Frame(body)
        bottom.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(12, 0))
        bottom.columnconfigure(2, weight=1)
        self.start_button = ttk.Button(bottom, text="Start", command=self.toggle_camera)
        self.start_button.grid(row=0, column=0)
        self.control_button = ttk.Button(
            bottom, text="Turn mouse control off", command=self.toggle_control, state="disabled"
        )
        self.control_button.grid(row=0, column=1, padx=8)
        self.status = tk.StringVar(value="Press Start to turn on the camera.")
        ttk.Label(bottom, textvariable=self.status).grid(row=0, column=2, sticky="w")

        self._apply_checks()
        self._tick()

    def _build_settings(self, parent: ttk.Frame) -> None:
        ttk.Label(parent, text="Camera").grid(row=0, column=0, sticky="w")
        ttk.Button(parent, text="Find cameras", command=self.refresh_cameras).grid(
            row=0, column=1, sticky="e", pady=2
        )
        self.camera = tk.StringVar()
        self.camera_box = ttk.Combobox(parent, textvariable=self.camera, state="readonly")
        self.camera_box.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(0, 4))
        self.camera_box.bind("<<ComboboxSelected>>", self._choose_camera)
        self._cameras: list[tuple[int, str]] = []
        self.refresh_cameras()
        for row, (name, label) in enumerate(SLIDERS, start=2):
            ttk.Label(parent, text=label).grid(row=row, column=0, sticky="w", padx=(0, 8))
            low, high = LIMITS[name]
            ttk.Scale(
                parent,
                from_=low,
                to=high,
                length=160,
                value=getattr(self.settings, name),
                command=lambda value, name=name: setattr(self.settings, name, float(value)),
            ).grid(row=row, column=1, pady=2)
        self.checks = {}
        for row, (name, label) in enumerate(CHECKBOXES, start=len(SLIDERS) + 2):
            self.checks[name] = tk.BooleanVar(value=getattr(self.settings, name))
            ttk.Checkbutton(
                parent, text=label, variable=self.checks[name], command=self._apply_checks
            ).grid(row=row, column=0, columnspan=2, sticky="w", pady=(4, 0))

    def refresh_cameras(self) -> None:
        """List the connected cameras again, for example after one is plugged in."""
        self._cameras = camera_choices(camera_names(), self.settings.camera_index)
        self.camera_box.configure(values=[label for _, label in self._cameras])
        self.camera.set(dict(self._cameras)[self.settings.camera_index])

    def _choose_camera(self, _event: object = None) -> None:
        """Show the chosen camera straight away.

        If the camera was off, it starts as a preview with mouse control off, so you can see
        which camera it is before it moves the mouse. If it was on, mouse control stays as it was.
        """
        number = self._cameras[self.camera_box.current()][0]
        if self.engine is not None and number == self.settings.camera_index:
            return
        self.settings.camera_index = number
        control = False
        if self.engine is not None:
            control = self.engine.control.is_set()
            self._stop_engine("Switching camera...")
        self.toggle_camera(control)

    def _apply_checks(self) -> None:
        for name, value in self.checks.items():
            setattr(self.settings, name, bool(value.get()))
        self.root.attributes("-topmost", self.settings.always_on_top)

    def toggle_camera(self, control: bool = True) -> None:
        """Start the camera, with mouse control on or off, or stop it."""
        if self.engine is not None:
            self._stop_engine("Camera off.")
            return
        if find_model() is None and not messagebox.askyesno(
            "Hand model needed",
            "HandMouse needs Google's MediaPipe hand model (about 8 MB). It is downloaded once "
            "from huggingface.co. Download it now?",
        ):
            return
        try:
            mouse = WindowsMouse()
        except OSError as error:
            messagebox.showerror("HandMouse", str(error))
            return
        self.engine = Engine(self.settings, mouse, open_devices, draw, control)
        self.engine.start()
        self.start_button.configure(text="Stop")
        self.control_button.configure(
            state="normal", text=f"Turn mouse control {'off' if control else 'on'}"
        )

    def toggle_control(self) -> None:
        if self.engine is None:
            return
        if self.engine.control.is_set():
            self.engine.control.clear()
            self.control_button.configure(text="Turn mouse control on")
        else:
            self.engine.control.set()
            self.control_button.configure(text="Turn mouse control off")

    def _stop_engine(self, message: str) -> None:
        if self.engine is not None:
            self.engine.stop()
            self.engine = None
        self.start_button.configure(text="Start")
        self.control_button.configure(state="disabled")
        self.preview.configure(image=self._blank)
        self._photo = None
        self.status.set(message)

    def _tick(self) -> None:
        down = hotkey_down()
        if down and not self._hotkey_was_down:
            self.toggle_control()
        self._hotkey_was_down = down

        engine = self.engine
        if engine is not None:
            if not engine.running:
                error = engine.error or "Hand tracking stopped."
                self._stop_engine("Stopped.")
                messagebox.showerror("HandMouse", error)
            else:
                self.status.set(engine.status)
                picture = engine.take_preview()
                if picture is not None:
                    self._photo = tk.PhotoImage(data=picture)  # keep a reference or tk drops it
                    self.preview.configure(image=self._photo)
        self.root.after(TICK_MS, self._tick)

    def close(self) -> None:
        if self.engine is not None:
            self.engine.stop()
        try:
            self.settings.save()
        except OSError:
            pass  # losing a preference is no reason to keep the window open
        self.root.destroy()


def main() -> None:
    if sys.platform == "win32":
        ctypes.windll.shcore.SetProcessDpiAwareness(1)  # sharp text on scaled screens
    root = tk.Tk()
    App(root)
    root.mainloop()
