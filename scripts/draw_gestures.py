"""Draws the gesture pictures in docs/images from the made-up hands the tests use.

Run from the repository root: python scripts/draw_gestures.py
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "tests")]

import hands  # noqa: E402

from handmouse.gestures import CONNECTIONS  # noqa: E402

OUT = ROOT / "docs" / "images"
SIZE = 200  # pixels per side
LEFT, TOP, SPAN = 0.22, 0.26, 0.70  # the part of the frame that is drawn
BONE, JOINT, TIP, MARK = "#9aa4b2", "#e6e9ef", "#4cc2ff", "#ffb347"
BADGE = (0.79, 0.40)  # where arrows and taps are drawn, right of the hand
TIPS = {"thumb": 4, "index": 8, "middle": 12, "ring": 16, "little": 20}

# name: (hand, fingertips to highlight, mark, caption)
GESTURES = {
    "move": (hands.OPEN, (), "all", "Open hand: move"),
    "fist": (hands.FIST, (), "", "Fist: lift off"),
    "left-click": (hands.LEFT_PINCH, ("thumb", "index"), "", "Click"),
    "drag": (hands.LEFT_PINCH, ("thumb", "index"), "all", "Hold and move: drag"),
    "right-click": (hands.RIGHT_PINCH, ("thumb", "middle"), "", "Right-click"),
    "zoom": (hands.RING_PINCH, ("thumb", "ring"), "updown", "Middle-click, zoom"),
    "scroll": (hands.TWO_FINGERS, ("index", "middle"), "all", "Scroll"),
    "three-swipe": (hands.THREE_FINGERS, ("index", "middle", "ring"), "all", "Three-finger swipe"),
    "three-tap": (hands.THREE_FINGERS, ("index", "middle", "ring"), "tap", "Three-finger tap"),
    "four-swipe": (hands.FOUR_SWIPE, ("index", "little"), "sideways", "Switch desktops"),
    "four-tap": (hands.FOUR_SWIPE, ("index", "little"), "tap", "Four-finger tap"),
}


def px(point: tuple[float, float]) -> tuple[float, float]:
    x, y = point
    return round((x - LEFT) / SPAN * SIZE, 1), round((y - TOP) / SPAN * SIZE, 1)


def arrow(dx: float, dy: float) -> str:
    (x1, y1), (x2, y2) = px(BADGE), px((BADGE[0] + dx, BADGE[1] + dy))
    return (
        f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{MARK}" stroke-width="4" '
        'stroke-linecap="round" marker-end="url(#head)"/>'
    )


def mark(kind: str) -> list[str]:
    step = 0.09
    if kind == "all":
        return [arrow(step, 0), arrow(-step, 0), arrow(0, step), arrow(0, -step)]
    if kind == "updown":
        return [arrow(0, step), arrow(0, -step)]
    if kind == "sideways":
        return [arrow(step, 0), arrow(-step, 0)]
    if kind == "tap":
        x, y = px(BADGE)
        return [
            f'<circle cx="{x}" cy="{y}" r="{r}" fill="none" stroke="{MARK}" '
            f'stroke-width="3" opacity="{o}"/>'
            for r, o in ((8, 1), (17, 0.6), (26, 0.3))
        ]
    return []


def draw(points: list[tuple[float, float]], tips: tuple[str, ...], kind: str, caption: str) -> str:
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{SIZE}" height="{SIZE + 30}" '
        f'viewBox="0 0 {SIZE} {SIZE + 30}" role="img" aria-label="{caption}">',
        f"<title>{caption}</title>",
        '<defs><marker id="head" viewBox="0 0 10 10" refX="5" refY="5" markerWidth="4" '
        f'markerHeight="4" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="{MARK}"/>'
        "</marker></defs>",
        f'<rect width="{SIZE}" height="{SIZE + 30}" rx="14" fill="#1f2430"/>',
    ]
    for a, b in CONNECTIONS:
        (x1, y1), (x2, y2) = px(points[a]), px(points[b])
        parts.append(
            f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{BONE}" '
            'stroke-width="5" stroke-linecap="round"/>'
        )
    lit = {TIPS[name] for name in tips}
    for i, point in enumerate(points):
        x, y = px(point)
        colour, radius = (TIP, 7) if i in lit else (JOINT, 4)
        parts.append(f'<circle cx="{x}" cy="{y}" r="{radius}" fill="{colour}"/>')
    parts += mark(kind)
    parts.append(
        f'<text x="{SIZE / 2}" y="{SIZE + 18}" fill="{JOINT}" font-family="Segoe UI, sans-serif" '
        f'font-size="15" text-anchor="middle">{caption}</text></svg>'
    )
    return "\n".join(parts) + "\n"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name, (points, tips, kind, caption) in GESTURES.items():
        (OUT / f"{name}.svg").write_text(draw(points, tips, kind, caption), encoding="utf-8")
    print(f"Drew {len(GESTURES)} pictures in {OUT}")


if __name__ == "__main__":
    main()
