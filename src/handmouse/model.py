"""Finds or downloads the MediaPipe hand landmark model."""

from __future__ import annotations

import sys
import urllib.request
import zipfile
from pathlib import Path

from handmouse.settings import data_dir

MODEL_NAME = "hand_landmarker.task"
# The address given on MediaPipe's hand landmarker page.
MODEL_URL = (
    "https://huggingface.co/litert-community/MediaPipe-HandLandmarker-Full"
    "/resolve/main/hand_landmarker.task"
)


def find_model() -> Path | None:
    """The model packed into the exe, else the downloaded one, else None."""
    bundled = Path(getattr(sys, "_MEIPASS", Path(__file__).parent)) / "models" / MODEL_NAME
    for path in (bundled, data_dir() / MODEL_NAME):
        if is_valid(path):
            return path
    return None


def is_valid(path: Path) -> bool:
    """A .task file is a zip that holds .tflite networks."""
    try:
        with zipfile.ZipFile(path) as bundle:
            return any(name.endswith(".tflite") for name in bundle.namelist())
    except (OSError, zipfile.BadZipFile):
        return False


def download_model(target: Path | None = None, url: str = MODEL_URL) -> Path:
    """Download to a temporary name first, so a broken download is never used."""
    target = target or data_dir() / MODEL_NAME
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_suffix(".part")
    try:
        with urllib.request.urlopen(url, timeout=30) as response, partial.open("wb") as out:
            while chunk := response.read(1 << 16):
                out.write(chunk)
        if not is_valid(partial):
            raise OSError("the downloaded hand model is not valid")
        partial.replace(target)
    finally:
        partial.unlink(missing_ok=True)
    return target


if __name__ == "__main__":  # used by scripts/build_exe.bat
    destination = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    if destination is None or not is_valid(destination):
        print(download_model(destination))
