"""Made-up hands for the tests: an upright palm facing the camera, in a square frame."""

from __future__ import annotations

BASES = {"index": 0.44, "middle": 0.50, "ring": 0.56, "little": 0.62}


def hand(up=("index", "middle", "ring", "little"), thumb=(0.30, 0.55), dx=0.0, dy=0.0):
    """21 points; fingers named in ``up`` are straight and the rest are curled into the palm."""
    points = [(0.52, 0.90), (0.44, 0.84), (0.38, 0.74), (0.33, 0.64), thumb]
    for name, x in BASES.items():
        ys = (0.60, 0.48, 0.41, 0.35) if name in up else (0.60, 0.50, 0.56, 0.63)
        points += [(x, y) for y in ys]
    return [(x + dx, y + dy) for x, y in points]


OPEN = hand()
LEFT_PINCH = hand(thumb=(0.44, 0.37))
RIGHT_PINCH = hand(thumb=(0.50, 0.37))
RING_PINCH = hand(thumb=(0.56, 0.37))
THREE_FINGERS = hand(up=("index", "middle", "ring"), thumb=(0.60, 0.66))
FOUR_SWIPE = hand(up=("index", "little"), thumb=(0.52, 0.60))
FIST = hand(up=(), thumb=(0.46, 0.62))
TWO_FINGERS = hand(up=("index", "middle"), thumb=(0.54, 0.66))


def shift(points, dx=0.0, dy=0.0):
    return [(x + dx, y + dy) for x, y in points]


def little_bent(tip_y, points=THREE_FINGERS):
    """``points`` with the little finger half bent: its tip at height ``tip_y``.

    Around 0.48 the tip is level with its middle joint, where a relaxed little finger often sits.
    """
    points = list(points)
    points[18], points[19], points[20] = (0.62, 0.48), (0.62, 0.47), (0.62, tip_y)
    return points
