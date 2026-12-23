"""User settings, stored as JSON in the user's app data folder."""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass, fields
from pathlib import Path

# name: (lowest, highest)
LIMITS: dict[str, tuple[float, float]] = {
    "camera_index": (0, 99),
    "speed": (1.0, 3.0),
    "smoothing": (0.0, 1.0),
    "pinch": (0.15, 0.45),
    "scroll_speed": (0.2, 3.0),
}


def data_dir() -> Path:
    base = os.environ.get("LOCALAPPDATA")
    return Path(base) / "HandMouse" if base else Path.home() / ".handmouse"


@dataclass
class Settings:
    camera_index: int = 0
    speed: float = 1.6  # higher: less hand movement to cross the screen
    smoothing: float = 0.5  # higher: steadier but slower to react
    pinch: float = 0.28  # higher: a looser pinch already counts as a click
    scroll_speed: float = 1.0
    touchpad_mode: bool = True  # False: hand position maps straight to screen position
    natural_scroll: bool = False  # True: the page follows the hand
    gestures: bool = True  # swipes, taps, zoom and middle click
    taps: bool = True  # three fingers: Search, index and little finger: Notification center
    media_swipes: bool = False  # True: three-finger swipes change the track and volume
    always_on_top: bool = True

    @classmethod
    def load(cls, path: Path | None = None) -> Settings:
        """Read settings; anything missing or invalid falls back to its default."""
        path = path or data_dir() / "settings.json"
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return cls()
        settings = cls()
        if not isinstance(raw, dict):
            return settings
        for field in fields(cls):
            value = raw.get(field.name)
            default = getattr(settings, field.name)
            if isinstance(default, bool):
                if isinstance(value, bool):
                    setattr(settings, field.name, value)
            elif isinstance(value, (int, float)) and not isinstance(value, bool):
                low, high = LIMITS[field.name]
                if low <= value <= high:  # also rejects NaN
                    setattr(settings, field.name, type(default)(value))
        return settings

    def save(self, path: Path | None = None) -> None:
        path = path or data_dir() / "settings.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(asdict(self), indent=2), encoding="utf-8")
