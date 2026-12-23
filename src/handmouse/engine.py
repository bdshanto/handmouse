"""Background thread: camera -> hand tracking -> mouse."""

from __future__ import annotations

import threading
import time
from collections.abc import Callable
from typing import Any

from handmouse.controller import HandController, Mouse
from handmouse.gestures import NO_SHAPE, read_pose
from handmouse.settings import Settings

MAX_BAD_FRAMES = 30


class Engine:
    """Runs until :meth:`stop`. The window polls ``status``, ``error`` and :meth:`take_preview`."""

    def __init__(
        self,
        settings: Settings,
        mouse: Mouse,
        open_devices: Callable[[int, Callable[[str], None]], tuple[Any, Any]],
        draw: Callable[..., bytes],
        control: bool = True,
    ) -> None:
        self.settings = settings
        self.status = "Starting..."
        self.error: str | None = None
        self.control = threading.Event()  # set: the hand moves the mouse
        if control:  # off: a preview that shows the hand but leaves the mouse alone
            self.control.set()
        self._controller = HandController(mouse, settings)
        self._open_devices = open_devices
        self._draw = draw
        self._stop = threading.Event()
        self._preview: bytes | None = None
        self._thread = threading.Thread(target=self._run, name="handmouse", daemon=True)

    def start(self) -> None:
        self._thread.start()

    def stop(self, timeout: float = 3.0) -> None:
        self._stop.set()
        self._thread.join(timeout)

    @property
    def running(self) -> bool:
        return self._thread.is_alive()

    def take_preview(self) -> bytes | None:
        preview, self._preview = self._preview, None
        return preview

    def _set_status(self, text: str) -> None:
        self.status = text

    def _run(self) -> None:
        camera = tracker = None
        try:
            camera, tracker = self._open_devices(self.settings.camera_index, self._set_status)
            self._loop(camera, tracker)
        except Exception as error:  # shown in the window; the thread must end cleanly
            self.error = str(error) or type(error).__name__
        finally:
            self._controller.release()  # never leave the mouse button held down
            for device in (camera, tracker):
                if device is not None:
                    device.close()

    def _loop(self, camera: Any, tracker: Any) -> None:
        bad_frames = 0
        shape = NO_SHAPE  # the last frame's hand shape
        while not self._stop.is_set():
            frame = camera.read()
            if frame is None:
                bad_frames += 1
                if bad_frames >= MAX_BAD_FRAMES:
                    raise OSError("The camera stopped sending pictures.")
                self._controller.update(None, time.monotonic())
                self._stop.wait(0.05)
                continue
            bad_frames = 0
            now = time.monotonic()
            landmarks = tracker.find(frame, now)
            active = self.control.is_set()
            if active:
                height, width = frame.shape[:2]
                pose = read_pose(landmarks, width / height, shape) if landmarks else None
                shape = pose.shape if pose else NO_SHAPE
                self._controller.update(pose, now)
                self.status = f"Mouse control ON: {self._controller.state}"
            else:
                self._controller.release()
                self.status = "Mouse control OFF" + (": hand seen" if landmarks else "")
            # In touchpad mode the whole picture is usable, so there is no smaller area to show.
            area = 1.0 if self.settings.touchpad_mode else self.settings.speed
            self._preview = self._draw(frame, landmarks, area, active)
