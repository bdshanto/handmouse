"""Turns 21 hand landmarks into finger measurements. No camera or OS code here."""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

Point = tuple[float, float]

WRIST = 0
THUMB_TIP = 4
INDEX_MCP, INDEX_TIP = 5, 8
MIDDLE_MCP, MIDDLE_TIP = 9, 12
RING_TIP = 16
PINKY_MCP = 17
# (middle joint, tip) for the index, middle, ring and little fingers.
FINGERS = ((6, 8), (10, 12), (14, 16), (18, 20))

# Hand shapes. FOUR stands in for a four-finger swipe, since an open hand already moves the cursor.
NO_SHAPE = ""
FIST = "fist"
TWO = "two fingers"
THREE = "three fingers"
FOUR = "index and little finger"

LANDMARK_COUNT = 21
CONNECTIONS = (
    (0, 1), (1, 2), (2, 3), (3, 4),
    (0, 5), (5, 6), (6, 7), (7, 8),
    (5, 9), (9, 10), (10, 11), (11, 12),
    (9, 13), (13, 14), (14, 15), (15, 16),
    (13, 17), (0, 17), (17, 18), (18, 19), (19, 20),
)  # fmt: skip


@dataclass(frozen=True)
class HandPose:
    """What the controller needs to know about one frame."""

    anchor: Point  # steady point between the index and middle knuckles, 0..1 in the frame
    index_pinch: float  # thumb-to-index gap divided by hand size
    middle_pinch: float  # thumb-to-middle gap divided by hand size
    ring_pinch: float  # thumb-to-ring gap divided by hand size
    shape: str  # one of the shapes above


def read_pose(landmarks: Sequence[Point], aspect: float = 4 / 3) -> HandPose:
    """Measure a hand.

    ``landmarks`` are (x, y) pairs from 0 to 1, and ``aspect`` is the frame's width / height,
    so that distances mean the same thing in both directions.
    """
    if len(landmarks) != LANDMARK_COUNT:
        raise ValueError(f"expected {LANDMARK_COUNT} landmarks, got {len(landmarks)}")

    def gap(a: int, b: int) -> float:
        ax, ay = landmarks[a]
        bx, by = landmarks[b]
        return math.hypot((ax - bx) * aspect, ay - by)

    # Palm length shrinks when the hand tilts to the camera; palm width covers that case.
    size = max(gap(WRIST, MIDDLE_MCP), gap(INDEX_MCP, PINKY_MCP) * 1.3, 1e-6)
    # Above 1 the fingertip is further from the wrist than its middle joint.
    reach = [gap(WRIST, tip) / max(gap(WRIST, pip), 1e-6) for pip, tip in FINGERS]
    straight = [r > 1.12 for r in reach]
    curled = [r < 0.95 for r in reach]

    if all(curled):
        shape = FIST
    elif straight[0] and straight[3] and curled[1] and curled[2]:
        shape = FOUR
    elif straight[0] and straight[1] and not straight[2] and not straight[3]:
        shape = TWO
    elif all(straight[:3]) and reach[3] < 1.0:
        shape = THREE
    else:
        shape = NO_SHAPE

    ix, iy = landmarks[INDEX_MCP]
    mx, my = landmarks[MIDDLE_MCP]
    return HandPose(
        anchor=((ix + mx) / 2, (iy + my) / 2),
        index_pinch=gap(THUMB_TIP, INDEX_TIP) / size,
        middle_pinch=gap(THUMB_TIP, MIDDLE_TIP) / size,
        ring_pinch=gap(THUMB_TIP, RING_TIP) / size,
        shape=shape,
    )
