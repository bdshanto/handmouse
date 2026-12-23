"""Camera and MediaPipe wrappers. The only module that imports cv2 and mediapipe."""

from __future__ import annotations

import sys
from pathlib import Path

import cv2
import mediapipe as mp
import numpy as np
from mediapipe.tasks.python import BaseOptions, vision

from handmouse.gestures import CONNECTIONS, Point


class Camera:
    def __init__(self, index: int) -> None:
        # DirectShow opens much faster than the default backend; fall back if it refuses.
        backends = (cv2.CAP_DSHOW, cv2.CAP_ANY) if sys.platform == "win32" else (cv2.CAP_ANY,)
        for backend in backends:
            self._capture = cv2.VideoCapture(index, backend)
            if self._capture.isOpened():
                break
            self._capture.release()
        else:
            raise OSError(
                f"Camera {index} could not be opened. Close other apps that use it, check "
                "Windows camera privacy settings, or try another camera number."
            )
        self._capture.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        self._capture.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        self._capture.set(cv2.CAP_PROP_BUFFERSIZE, 1)

    def read(self) -> np.ndarray | None:
        """The next frame, mirrored so that moving right moves the cursor right."""
        ok, frame = self._capture.read()
        return cv2.flip(frame, 1) if ok else None

    def close(self) -> None:
        self._capture.release()


class HandTracker:
    def __init__(self, model: Path) -> None:
        options = vision.HandLandmarkerOptions(
            # Passing bytes avoids trouble with non-English characters in the path.
            base_options=BaseOptions(model_asset_buffer=model.read_bytes()),
            running_mode=vision.RunningMode.VIDEO,
            num_hands=1,
            min_hand_detection_confidence=0.6,
            min_hand_presence_confidence=0.6,
            min_tracking_confidence=0.6,
        )
        self._landmarker = vision.HandLandmarker.create_from_options(options)
        self._timestamp = -1

    def find(self, frame: np.ndarray, now: float) -> list[Point] | None:
        """The hand's 21 points from 0 to 1, or None. ``now`` is in seconds."""
        self._timestamp = max(self._timestamp + 1, int(now * 1000))  # must always increase
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        hands = self._landmarker.detect_for_video(image, self._timestamp).hand_landmarks
        return [(point.x, point.y) for point in hands[0]] if hands else None

    def close(self) -> None:
        self._landmarker.close()


def draw_preview(
    frame: np.ndarray, landmarks: list[Point] | None, speed: float, active: bool
) -> bytes:
    """Draw the hand and the control area, and return the picture as PPM for tkinter."""
    height, width = frame.shape[:2]
    colour = (80, 200, 80) if active else (150, 150, 150)
    margin = (1 - 1 / speed) / 2
    top_left = int(margin * width), int(margin * height)
    bottom_right = int((1 - margin) * width) - 1, int((1 - margin) * height) - 1
    cv2.rectangle(frame, top_left, bottom_right, colour, 1, cv2.LINE_AA)
    if landmarks:
        points = [(int(x * width), int(y * height)) for x, y in landmarks]
        for a, b in CONNECTIONS:
            cv2.line(frame, points[a], points[b], colour, 2, cv2.LINE_AA)
        for point in points:
            cv2.circle(frame, point, 4, (255, 255, 255), -1, cv2.LINE_AA)
    small = cv2.resize(frame, (480, round(480 * height / width)), interpolation=cv2.INTER_AREA)
    return cv2.imencode(".ppm", small)[1].tobytes()
