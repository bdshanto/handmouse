"""Decides what the mouse should do from a stream of hand poses."""

from __future__ import annotations

import math
from typing import Protocol

from handmouse.filters import OneEuroFilter
from handmouse.gestures import HandPose, Point
from handmouse.settings import Settings

PINCH_RELEASE = 1.5  # a pinch opens at this multiple of the closing distance
PINCH_FRAMES = 2  # frames a pinch must last before it counts
POSE_FRAMES = 3  # frames a fist or two-finger pose must last
DRAG_START = 0.025  # screen fraction to move before a held pinch becomes a drag
DOUBLE_CLICK_SECONDS = 0.6
DOUBLE_CLICK_RADIUS = 0.04
LOST_HAND_SECONDS = 0.3
SCROLL_GAIN = 40.0  # wheel notches for moving the hand one full frame height


class Mouse(Protocol):
    def move(self, x: float, y: float) -> None: ...
    def left_down(self) -> None: ...
    def left_up(self) -> None: ...
    def right_click(self) -> None: ...
    def scroll(self, notches: float) -> None: ...


def _clamp(value: float) -> float:
    return min(max(value, 0.0), 1.0)


def _distance(a: Point, b: Point) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])


class HandController:
    """Feed it one pose per frame with :meth:`update`. ``state`` describes the current action."""

    def __init__(self, mouse: Mouse, settings: Settings) -> None:
        self.mouse = mouse
        self.settings = settings
        self._x = OneEuroFilter()
        self._y = OneEuroFilter()
        self._left = False
        self._last_click: tuple[float, Point] | None = None
        self._last_seen = 0.0
        self._cursor: Point = (0.5, 0.5)
        self._forget_hand()

    def _forget_hand(self) -> None:
        self.state = "no hand"
        self._x.reset()
        self._y.reset()
        self._offset = (0.0, 0.0)
        self._press_target: Point | None = None
        self._left_frames = self._right_frames = 0
        self._fist_frames = self._scroll_frames = 0
        self._right = False
        self._scroll_y: float | None = None

    def release(self) -> None:
        """Let go of the button and start fresh. Always call this when control stops."""
        if self._left:
            self._left = False
            self.mouse.left_up()
        self._last_click = None
        self._forget_hand()

    def update(self, pose: HandPose | None, now: float) -> None:
        if pose is None:
            # Tracking often drops for a frame or two; that must not end a drag.
            if now - self._last_seen > LOST_HAND_SECONDS:
                self.release()
            return
        self._last_seen = now

        target = self._target(pose.anchor, now)
        self._read_buttons(pose)

        if self._left:
            if self._left_frames == 0:
                self._end_press(now)
            else:
                self._drag(target)
            return
        if self._right:
            self.state = "right click"
            return
        if self._fist_frames >= POSE_FRAMES:
            self.state = "paused (fist)"
            self._scroll_y = None
            return
        if self._scroll_frames >= POSE_FRAMES:
            self._scroll(pose.anchor[1])
            return
        self._scroll_y = None
        if self._left_frames >= PINCH_FRAMES:
            self._start_press(target, now)
            return
        if self._right_frames >= PINCH_FRAMES:
            self._right = True
            self.state = "right click"
            self.mouse.right_click()
            return
        if self._left_frames or self._right_frames or self._fist_frames:
            return  # hold still while a gesture is being confirmed, so clicks land on target
        self._offset = (self._offset[0] * 0.8, self._offset[1] * 0.8)
        self.state = "moving"
        self._move(target)

    def _target(self, anchor: Point, now: float) -> Point:
        """Map the hand in the camera frame to a smoothed 0..1 screen position."""
        speed, smoothing = self.settings.speed, self.settings.smoothing
        self._x.min_cutoff = self._y.min_cutoff = 4.0 * (0.1**smoothing)
        x = self._x(_clamp((anchor[0] - 0.5) * speed + 0.5), now)
        y = self._y(_clamp((anchor[1] - 0.5) * speed + 0.5), now)
        return x, y

    def _read_buttons(self, pose: HandPose) -> None:
        close, open_ = self.settings.pinch, self.settings.pinch * PINCH_RELEASE
        # A fist brings the thumb close to the fingers, so it never starts a pinch.
        may_start = not pose.is_fist and not self._scroll_frames
        index_closed = pose.index_pinch < close and pose.index_pinch <= pose.middle_pinch
        middle_closed = pose.middle_pinch < close and pose.middle_pinch < pose.index_pinch

        if self._left:
            self._left_frames = int(pose.index_pinch < open_)
        else:
            started = may_start and index_closed and not self._right
            self._left_frames = self._left_frames + 1 if started else 0
        if self._right:
            self._right = pose.middle_pinch < open_
            self._right_frames = 0
        else:
            started = may_start and middle_closed and not self._left
            self._right_frames = self._right_frames + 1 if started else 0

        self._fist_frames = self._fist_frames + 1 if pose.is_fist else 0
        self._scroll_frames = self._scroll_frames + 1 if pose.is_two_fingers else 0

    def _start_press(self, target: Point, now: float) -> None:
        if self._last_click is not None:
            when, where = self._last_click
            # Windows needs both clicks within a few pixels to see a double-click.
            if (
                now - when < DOUBLE_CLICK_SECONDS
                and _distance(where, self._cursor) < DOUBLE_CLICK_RADIUS
            ):
                self._cursor = where
                self.mouse.move(*where)
        self._left = True
        self._press_target = target
        self._offset = (self._cursor[0] - target[0], self._cursor[1] - target[1])
        self.state = "click"
        self.mouse.left_down()

    def _drag(self, target: Point) -> None:
        if self._press_target is not None:
            if _distance(target, self._press_target) < DRAG_START:
                return
            self._offset = (self._cursor[0] - target[0], self._cursor[1] - target[1])
            self._press_target = None
        self.state = "dragging"
        self._move(target)

    def _end_press(self, now: float) -> None:
        was_click = self._press_target is not None
        self._left = False
        self._press_target = None
        self._last_click = (now, self._cursor) if was_click else None
        self.mouse.left_up()

    def _scroll(self, y: float) -> None:
        self.state = "scrolling"
        if self._scroll_y is not None and y != self._scroll_y:
            self.mouse.scroll((self._scroll_y - y) * SCROLL_GAIN * self.settings.scroll_speed)
        self._scroll_y = y

    def _move(self, target: Point) -> None:
        self._cursor = (
            _clamp(target[0] + self._offset[0]),
            _clamp(target[1] + self._offset[1]),
        )
        self.mouse.move(*self._cursor)
