"""Decides what the mouse should do from a stream of hand poses."""

from __future__ import annotations

import math
from typing import Protocol

from handmouse.filters import OneEuroFilter
from handmouse.gestures import FIST, FOUR, NO_SHAPE, THREE, TWO, HandPose, Point
from handmouse.settings import Settings

PINCH_RELEASE = 1.5  # a pinch opens at this multiple of the closing distance
PINCH_FRAMES = 2  # frames a pinch must last before it counts
SHAPE_FRAMES = 3  # frames a new hand shape must last before it counts
DRAG_START = 0.025  # distance to move before a held pinch becomes a drag
DOUBLE_CLICK_SECONDS = 0.6
DOUBLE_CLICK_RADIUS = 0.04
LOST_HAND_SECONDS = 0.3

# Distances below are fractions of the camera frame.
SCROLL_START = 0.02  # move this far before scrolling starts and its direction is chosen
SCROLL_GAIN = 40.0  # wheel notches for moving the hand one full frame
GLIDE_START = 4.0  # notches per second needed for scrolling to carry on after a flick
GLIDE_STOP = 0.5
GLIDE_SECONDS = 0.35  # larger: a flick scrolls for longer
ZOOM_START = 0.02
ZOOM_GAIN = 30.0
SWIPE = 0.12
SWITCH_STEP = 0.08  # extra distance per app once the app switcher is open
VOLUME_STEP = 0.03  # distance per volume step once a volume swipe has started
TAP_MOVE = 0.03  # a tap moves less than this
TAP_SECONDS = 0.6  # and ends this soon after its shape is recognised


class Mouse(Protocol):
    def position(self) -> Point | None: ...
    def move(self, x: float, y: float) -> None: ...
    def left_down(self) -> None: ...
    def left_up(self) -> None: ...
    def right_click(self) -> None: ...
    def middle_click(self) -> None: ...
    def scroll(self, notches: float) -> None: ...
    def scroll_sideways(self, notches: float) -> None: ...
    def zoom(self, notches: float) -> None: ...
    def task_view(self) -> None: ...
    def show_desktop(self) -> None: ...
    def switch_desktop(self, forward: bool) -> None: ...
    def switch_app(self, forward: bool) -> None: ...
    def finish_switch(self) -> None: ...
    def search(self) -> None: ...
    def notifications(self) -> None: ...
    def change_track(self, forward: bool) -> None: ...
    def change_volume(self, up: bool) -> None: ...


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
        self._held: str | None = None  # the pinch in progress: "left", "right" or "ring"
        self._switching = False  # the app switcher is open, so Alt is held down
        self._touchpad = settings.touchpad_mode
        self._last_click: tuple[float, Point] | None = None
        self._last_seen = 0.0
        self._cursor: Point = (0.5, 0.5)
        self._forget_hand()

    def _forget_hand(self) -> None:
        self.state = "no hand"
        self._x.reset()
        self._y.reset()
        self._previous: Point | None = None
        self._dt = 1 / 30
        self._synced = False  # whether _cursor matches the real cursor (touchpad mode)
        self._offset = (0.0, 0.0)
        self._press_target: Point | None = None
        self._pinch: str | None = None
        self._pinch_frames = 0
        self._shape = self._next_shape = self._shape_before = NO_SHAPE
        self._shape_frames = 0
        self._shape_since = 0.0
        self._glide = 0.0
        self._glide_sideways = False
        self._reset_motion()

    def _reset_motion(self) -> None:
        """Forget where a scroll, zoom or swipe began."""
        self._origin: Point | None = None
        self._last: Point | None = None
        self._started = False
        self._sideways = False
        self._scroll_rate = 0.0
        self._volume = False  # a volume swipe is in progress
        self._wander = 0.0  # furthest the hand has gone from where a swipe began

    def release(self) -> None:
        """Let go of every button and key. Always call this when control stops."""
        if self._held == "left":
            self.mouse.left_up()
        self._held = None
        self._end_switch()
        self._last_click = None
        self._forget_hand()

    def update(self, pose: HandPose | None, now: float) -> None:
        if self._touchpad != self.settings.touchpad_mode:
            self._touchpad = self.settings.touchpad_mode
            self.release()
        if pose is None:
            # Tracking often drops for a frame or two; that must not end a drag.
            if now - self._last_seen > LOST_HAND_SECONDS:
                self.release()
            return
        self._dt = min(max(now - self._last_seen, 1e-3), 0.1)
        self._last_seen = now

        target = self._target(pose.anchor, now)
        previous, self._previous = self._previous or target, target
        step = (target[0] - previous[0], target[1] - previous[1])

        closed = self._closed_pinch(pose)
        if self._held is not None:
            self._hold(pose, target, step, now)
            return
        shape = self._read_shape(pose, closed, now)
        self._run_glide()
        if self._shape != NO_SHAPE:
            self._synced = False
            self._pinch_frames = 0
            if shape == self._shape:  # skip frames where the shape is flickering or ending
                self._run_shape(pose.anchor)
            return

        if closed is not None and shape == NO_SHAPE:
            self._pinch_frames = self._pinch_frames + 1 if closed == self._pinch else 1
        else:
            self._pinch_frames = 0
        self._pinch = closed
        if self._pinch_frames >= PINCH_FRAMES:
            self._start_pinch(target, now)
            return
        if self._pinch_frames or shape != NO_SHAPE:
            return  # hold still while a gesture is being confirmed, so clicks land on target
        self._offset = (self._offset[0] * 0.8, self._offset[1] * 0.8)
        self.state = "moving"
        self._move(target, step)

    # --- reading the hand -------------------------------------------------------------------

    def _target(self, anchor: Point, now: float) -> Point:
        """The smoothed hand: a screen position, or in touchpad mode a place in the frame."""
        self._x.min_cutoff = self._y.min_cutoff = 4.0 * (0.1**self.settings.smoothing)
        if self._touchpad:
            return self._x(anchor[0], now), self._y(anchor[1], now)
        speed = self.settings.speed
        x = self._x(_clamp((anchor[0] - 0.5) * speed + 0.5), now)
        y = self._y(_clamp((anchor[1] - 0.5) * speed + 0.5), now)
        return x, y

    def _gaps(self, pose: HandPose) -> dict[str, float]:
        gaps = {"left": pose.index_pinch, "right": pose.middle_pinch}
        if self.settings.gestures:
            gaps["ring"] = pose.ring_pinch
        return gaps

    def _closed_pinch(self, pose: HandPose) -> str | None:
        gaps = self._gaps(pose)
        name = min(gaps, key=gaps.__getitem__)
        return name if gaps[name] < self.settings.pinch else None

    def _read_shape(self, pose: HandPose, closed: str | None, now: float) -> str:
        """Track the hand shape. ``self._shape`` changes only once a new one is steady."""
        shape = pose.shape
        if shape in (THREE, FOUR) and not self.settings.gestures:
            shape = NO_SHAPE
        if shape == THREE and closed is not None:
            shape = NO_SHAPE  # a pinch with a drooping little finger
        if shape == self._shape:
            self._shape_frames = 0
        elif shape == self._next_shape:
            self._shape_frames += 1
        else:
            self._shape_frames = 1
        self._next_shape = shape
        if self._shape_frames >= SHAPE_FRAMES:
            self._end_shape(shape, now)
            self._shape_before, self._shape, self._shape_frames = self._shape, shape, 0
            self._shape_since = now
        return shape

    # --- pinches ----------------------------------------------------------------------------

    def _start_pinch(self, target: Point, now: float) -> None:
        self._held, self._pinch_frames = self._pinch, 0
        self._glide = 0.0
        self._reset_motion()
        if self._held == "left":
            self._start_press(target, now)
        elif self._held == "right":
            self.state = "right click"
            self.mouse.right_click()
        else:
            self.state = "middle click / zoom"

    def _hold(self, pose: HandPose, target: Point, step: Point, now: float) -> None:
        still_closed = self._gaps(pose).get(self._held, 1.0) < self.settings.pinch * PINCH_RELEASE
        if self._held == "left":
            if still_closed:
                self._drag(target, step)
            else:
                self._end_press(now)
        elif self._held == "ring":
            if still_closed:
                self._zoom(pose.anchor)
            elif not self._started:
                self.mouse.middle_click()
        if not still_closed:
            self._held = None
            self._reset_motion()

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
        self._press_target = target
        self._offset = (self._cursor[0] - target[0], self._cursor[1] - target[1])
        self.state = "click"
        self.mouse.left_down()

    def _drag(self, target: Point, step: Point) -> None:
        if self._press_target is not None:
            if _distance(target, self._press_target) < DRAG_START:
                return
            self._offset = (self._cursor[0] - target[0], self._cursor[1] - target[1])
            self._press_target = None
        self.state = "dragging"
        self._move(target, step)

    def _end_press(self, now: float) -> None:
        was_click = self._press_target is not None
        self._press_target = None
        self._last_click = (now, self._cursor) if was_click else None
        self.mouse.left_up()

    def _zoom(self, anchor: Point) -> None:
        if self._last is None:
            self._last = anchor
        if not self._started and abs(anchor[1] - self._last[1]) < ZOOM_START:
            return
        self._started = True
        self.state = "zooming"
        self.mouse.zoom((self._last[1] - anchor[1]) * ZOOM_GAIN)
        self._last = anchor

    # --- hand shapes ------------------------------------------------------------------------

    def _run_shape(self, anchor: Point) -> None:
        if self._shape == FIST:
            self.state = "paused (fist)"
        elif self._shape == TWO:
            self._scroll(anchor)
        else:
            self._swipe(anchor)

    def _end_shape(self, new_shape: str, now: float) -> None:
        if self._is_tap(new_shape, now):
            if self._shape == THREE:
                self.state = "search"
                self.mouse.search()
            else:
                self.state = "notifications"
                self.mouse.notifications()
        self._end_switch()
        if self._shape == TWO and new_shape == NO_SHAPE and abs(self._scroll_rate) > GLIDE_START:
            self._glide, self._glide_sideways = self._scroll_rate, self._sideways
        elif new_shape != NO_SHAPE:
            self._glide = 0.0
        self._reset_motion()

    def _is_tap(self, new_shape: str, now: float) -> bool:
        """A quick three- or four-finger shape, from an open hand back to an open hand.

        Coming from a fist does not count: fingers often pass through three up as a fist opens.
        """
        return (
            self.settings.taps
            and self._shape in (THREE, FOUR)
            and self._shape_before == NO_SHAPE
            and new_shape == NO_SHAPE
            and not (self._started or self._switching or self._volume)
            and self._wander < TAP_MOVE
            and now - self._shape_since < TAP_SECONDS
        )

    def _scroll(self, anchor: Point) -> None:
        self.state = "scrolling"
        if self._last is None:
            self._last = anchor
        dx, dy = anchor[0] - self._last[0], anchor[1] - self._last[1]
        if not self._started:
            if max(abs(dx), abs(dy)) < SCROLL_START:
                return
            self._started = True
            self._sideways = abs(dx) > abs(dy)
        self._last = anchor
        # Moving the hand right or up scrolls right or up; natural scrolling drags the page.
        notches = (dx if self._sideways else -dy) * SCROLL_GAIN * self.settings.scroll_speed
        if self.settings.natural_scroll:
            notches = -notches
        self._scroll_rate += 0.4 * (notches / self._dt - self._scroll_rate)
        self._send_scroll(notches, self._sideways)

    def _send_scroll(self, notches: float, sideways: bool) -> None:
        if notches:
            (self.mouse.scroll_sideways if sideways else self.mouse.scroll)(notches)

    def _run_glide(self) -> None:
        if not self._glide:
            return
        self._send_scroll(self._glide * self._dt, self._glide_sideways)
        self._glide *= math.exp(-self._dt / GLIDE_SECONDS)
        if abs(self._glide) < GLIDE_STOP:
            self._glide = 0.0

    def _swipe(self, anchor: Point) -> None:
        if self._origin is None:
            self._origin = anchor
        dx, dy = anchor[0] - self._origin[0], anchor[1] - self._origin[1]
        self._wander = max(self._wander, abs(dx), abs(dy))
        if self._switching:
            if abs(dx) >= SWITCH_STEP:
                self.mouse.switch_app(dx > 0)
                self._origin = anchor
            return
        if self._volume:
            if abs(dy) >= VOLUME_STEP:
                self.mouse.change_volume(dy < 0)
                self._origin = anchor
            return
        if self._started:
            return  # one action per swipe
        self.state = "swipe: move your hand"
        if max(abs(dx), abs(dy)) < SWIPE:
            return
        sideways = abs(dx) > abs(dy)
        if self._shape == THREE and self.settings.media_swipes:
            self._media_swipe(anchor, dx, dy, sideways)
            return
        if self._shape == THREE and sideways:
            self.state = "switching apps"
            self._switching = True
            self._origin = anchor
            self.mouse.switch_app(dx > 0)
            return
        self._started = True
        if sideways:
            self.state = "switched desktop"
            self.mouse.switch_desktop(dx < 0)  # like a touchpad: swipe left for the next one
        elif dy < 0:
            self.state = "task view"
            self.mouse.task_view()
        else:
            self.state = "show desktop"
            self.mouse.show_desktop()

    def _media_swipe(self, anchor: Point, dx: float, dy: float, sideways: bool) -> None:
        """Windows' "Change audio and volume" swipes: sideways for the track, up or down for
        the volume, which keeps stepping while the hand keeps moving."""
        if sideways:
            self._started = True
            self.state = "next track" if dx > 0 else "previous track"
            self.mouse.change_track(dx > 0)
            return
        self.state = "volume"
        self._volume = True
        self._origin = anchor
        self.mouse.change_volume(dy < 0)

    def _end_switch(self) -> None:
        if self._switching:
            self._switching = False
            self.mouse.finish_switch()

    # --- moving -----------------------------------------------------------------------------

    def _move(self, target: Point, step: Point) -> None:
        if self._touchpad:
            if not self._synced:
                self._cursor = self.mouse.position() or self._cursor
                self._synced = True
            # Slow movements are precise and quick ones travel further, as on a touchpad.
            hand_speed = math.hypot(*step) / self._dt
            gain = self.settings.speed * min(0.5 + hand_speed, 2.5)
            x, y = self._cursor[0] + step[0] * gain, self._cursor[1] + step[1] * gain
        else:
            x, y = target[0] + self._offset[0], target[1] + self._offset[1]
        self._cursor = (_clamp(x), _clamp(y))
        self.mouse.move(*self._cursor)
