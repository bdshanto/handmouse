import pytest
from hands import (
    FIST,
    FOUR_SWIPE,
    LEFT_PINCH,
    OPEN,
    RIGHT_PINCH,
    RING_PINCH,
    THREE_FINGERS,
    TWO_FINGERS,
    hand,
    shift,
)

from handmouse.controller import HandController
from handmouse.gestures import read_pose
from handmouse.settings import Settings


class FakeMouse:
    def __init__(self):
        self.events = []
        self.at = (0.5, 0.5)

    def position(self):
        return self.at

    def move(self, x, y):
        self.at = (x, y)
        self.events.append(("move", x, y))

    def left_down(self):
        self.events.append(("down",))

    def left_up(self):
        self.events.append(("up",))

    def right_click(self):
        self.events.append(("right",))

    def __getattr__(self, name):
        """Record the other actions under their own names."""
        return lambda *args: self.events.append((name, *args))


class Rig:
    """Plays hands into a controller at 30 frames a second."""

    def __init__(self, touchpad=False, **settings):
        self.mouse = FakeMouse()
        self.settings = Settings(touchpad_mode=touchpad, **settings)
        self.controller = HandController(self.mouse, self.settings)
        self.now = 100.0
        self.shape = ""  # the last frame's shape, as the engine keeps it

    def play(self, points, frames=1):
        for _ in range(frames):
            pose = read_pose(points, 1.0, self.shape) if points else None
            self.shape = pose.shape if pose else ""
            self.now += 1 / 30
            self.controller.update(pose, self.now)

    def glide(self, points, frames, dx=0.0, dy=0.0):
        """Move a hand by (dx, dy) in even steps."""
        for i in range(1, frames + 1):
            self.play(shift(points, dx * i / frames, dy * i / frames))

    def actions(self):
        return [e for e in self.mouse.events if e[0] != "move"]

    def names(self):
        return [e[0] for e in self.mouse.events if e[0] != "move"]

    def moves(self):
        return [e[1:] for e in self.mouse.events if e[0] == "move"]


@pytest.fixture
def rig():
    return Rig()


def test_cursor_follows_hand_right_and_down(rig):
    rig.play(OPEN, 10)
    start = rig.moves()[-1]
    rig.play(hand(dx=0.1, dy=0.1), 30)
    end = rig.moves()[-1]
    assert end[0] == pytest.approx(start[0] + 0.16, abs=0.01)  # 0.1 * default speed 1.6
    assert end[1] > start[1]
    assert rig.names() == []


def test_cursor_stays_on_screen(rig):
    rig.play(hand(dx=2, dy=2), 5)
    rig.play(hand(dx=-2, dy=-2), 60)
    assert all(0 <= v <= 1 for move in rig.moves() for v in move)


def test_click_does_not_move_the_cursor(rig):
    rig.play(OPEN, 10)
    before = len(rig.moves())
    rig.play(LEFT_PINCH, 5)
    assert len(rig.moves()) == before
    rig.play(OPEN, 3)
    assert rig.names() == ["down", "up"]


def test_one_frame_of_noise_is_not_a_click(rig):
    rig.play(OPEN, 5)
    rig.play(LEFT_PINCH, 1)
    rig.play(OPEN, 5)
    assert rig.names() == []


def test_double_click_lands_on_the_same_spot(rig):
    rig.play(OPEN, 10)
    spot = rig.moves()[-1]
    rig.play(LEFT_PINCH, 3)
    rig.play(hand(dx=0.012), 4)  # the hand drifts a little between the clicks
    assert rig.moves()[-1] != spot
    rig.play(hand(thumb=(0.44, 0.37), dx=0.012), 3)
    assert rig.names() == ["down", "up", "down"]
    assert rig.moves()[-1] == spot


def test_drag_moves_without_a_jump(rig):
    rig.play(OPEN, 10)
    for step in range(20):
        rig.play(hand(thumb=(0.44, 0.37), dx=step * 0.01))
    assert rig.names() == ["down"]
    assert rig.controller.state == "dragging"
    xs = [m[0] for m in rig.moves()]
    assert xs[-1] > xs[0] + 0.15
    assert max(b - a for a, b in zip(xs, xs[1:], strict=False)) < 0.03
    rig.play(hand(dx=0.19), 3)
    assert rig.names() == ["down", "up"]


def test_right_click_fires_once(rig):
    rig.play(OPEN, 5)
    rig.play(RIGHT_PINCH, 20)
    rig.play(OPEN, 5)
    assert rig.names() == ["right"]


def test_two_fingers_scroll_in_the_direction_of_the_hand(rig):
    rig.play(TWO_FINGERS, 5)
    moves = len(rig.moves())
    rig.play(hand(up=("index", "middle"), thumb=(0.54, 0.66), dy=-0.05), 1)
    assert rig.mouse.events[-1] == ("scroll", pytest.approx(2.0))
    assert len(rig.moves()) == moves


def test_fist_pauses_and_never_clicks(rig):
    rig.play(OPEN, 5)
    before = len(rig.mouse.events)
    rig.play(FIST, 20)
    rig.play([(x + 0.2, y) for x, y in FIST], 20)
    assert len(rig.mouse.events) == before


def test_short_tracking_gap_keeps_the_drag_but_a_long_one_lets_go(rig):
    rig.play(OPEN, 5)
    rig.play(LEFT_PINCH, 5)
    rig.play(None, 3)
    assert rig.names() == ["down"]
    rig.play(None, 20)
    assert rig.names() == ["down", "up"]


def test_release_lets_go_once(rig):
    rig.play(LEFT_PINCH, 5)
    rig.controller.release()
    rig.controller.release()
    assert rig.names() == ["down", "up"]


def total(rig, name):
    return sum(e[1] for e in rig.mouse.events if e[0] == name)


def test_sideways_scroll_stays_sideways(rig):
    rig.play(TWO_FINGERS, 5)
    rig.glide(TWO_FINGERS, 10, dx=0.1, dy=0.03)
    assert set(rig.names()) == {"scroll_sideways"}
    assert total(rig, "scroll_sideways") == pytest.approx(4.0)


def test_natural_scroll_reverses():
    rig = Rig(natural_scroll=True)
    rig.play(TWO_FINGERS, 5)
    rig.play(shift(TWO_FINGERS, dy=-0.05))
    assert total(rig, "scroll") == pytest.approx(-2.0)


def test_shaky_hand_does_not_scroll(rig):
    for i in range(30):
        rig.play(shift(TWO_FINGERS, dy=0.005 * (i % 2)))
    assert rig.names() == []


def test_flick_keeps_scrolling_then_stops(rig):
    rig.play(TWO_FINGERS, 5)
    rig.glide(TWO_FINGERS, 6, dy=-0.2)
    before = total(rig, "scroll")
    rig.play(shift(OPEN, dy=-0.2), 60)
    assert total(rig, "scroll") > before + 1
    count = len(rig.names())
    rig.play(shift(OPEN, dy=-0.2), 30)
    assert len(rig.names()) == count


def test_scroll_that_stops_first_does_not_glide(rig):
    rig.play(TWO_FINGERS, 5)
    rig.glide(TWO_FINGERS, 6, dy=-0.2)
    rig.play(shift(TWO_FINGERS, dy=-0.2), 15)
    before = total(rig, "scroll")
    rig.play(shift(OPEN, dy=-0.2), 30)
    assert total(rig, "scroll") == before


def test_click_stops_a_glide(rig):
    rig.play(TWO_FINGERS, 5)
    rig.glide(TWO_FINGERS, 6, dy=-0.2)
    rig.play(OPEN, 4)
    rig.play(LEFT_PINCH, 3)
    count = len(rig.names())
    rig.play(LEFT_PINCH, 10)
    assert len(rig.names()) == count and rig.names()[-1] == "down"


def test_ring_pinch_is_a_middle_click(rig):
    rig.play(RING_PINCH, 6)
    rig.play(OPEN, 3)
    assert rig.names() == ["middle_click"]


def test_ring_pinch_and_move_zooms(rig):
    rig.play(RING_PINCH, 4)
    rig.glide(RING_PINCH, 10, dy=-0.1)
    rig.play(shift(OPEN, dy=-0.1), 3)
    assert set(rig.names()) == {"zoom"}
    assert total(rig, "zoom") == pytest.approx(3.0)


@pytest.mark.parametrize(
    ("points", "dx", "dy", "expected"),
    [
        (THREE_FINGERS, 0, -0.2, ("task_view",)),
        (THREE_FINGERS, 0, 0.2, ("show_desktop",)),
        (FOUR_SWIPE, -0.2, 0, ("switch_desktop", True)),
        (FOUR_SWIPE, 0.2, 0, ("switch_desktop", False)),
    ],
)
def test_a_swipe_acts_once(rig, points, dx, dy, expected):
    rig.play(points, 5)
    rig.glide(points, 10, dx, dy)
    rig.play(shift(points, dx * 2, dy * 2), 5)
    assert rig.actions() == [expected]


def test_app_switcher_steps_and_closes(rig):
    rig.play(THREE_FINGERS, 5)
    rig.glide(THREE_FINGERS, 20, dx=0.25)
    assert rig.actions() == [("switch_app", True)] * 2
    rig.play(shift(OPEN, dx=0.25), 1)  # one odd frame must not choose an app
    assert "finish_switch" not in rig.names()
    rig.play(shift(OPEN, dx=0.25), 3)
    assert rig.names()[-1] == "finish_switch"


def test_app_switcher_closes_when_control_stops(rig):
    rig.play(THREE_FINGERS, 5)
    rig.glide(THREE_FINGERS, 10, dx=0.15)
    rig.controller.release()
    rig.controller.release()
    assert rig.names() == ["switch_app", "finish_switch"]


def test_gestures_can_be_turned_off():
    rig = Rig(gestures=False)
    for points in (THREE_FINGERS, FOUR_SWIPE, RING_PINCH):
        rig.play(points, 5)
        rig.glide(points, 10, dx=0.2)
    assert not set(rig.names()) & {"switch_app", "switch_desktop", "zoom", "middle_click"}


def test_touchpad_starts_from_the_real_cursor():
    rig = Rig(touchpad=True)
    rig.mouse.at = (0.2, 0.8)
    rig.play(shift(OPEN, dx=0.3), 5)
    assert rig.mouse.at == pytest.approx((0.2, 0.8))


def test_touchpad_fist_lifts_the_finger():
    rig = Rig(touchpad=True)
    rig.play(OPEN, 5)
    rig.glide(OPEN, 15, dx=0.2)
    rig.play(shift(OPEN, dx=0.2), 20)
    there = rig.mouse.at
    assert there[0] > 0.6
    rig.play(shift(FIST, dx=0.2), 5)
    rig.glide(shift(FIST, dx=0.2), 15, dx=-0.2)
    rig.play(FIST, 20)
    rig.play(OPEN, 10)
    assert rig.mouse.at == pytest.approx(there, abs=0.01)


def test_touchpad_quick_moves_travel_further():
    ends = []
    for frames in (5, 60):
        rig = Rig(touchpad=True)
        rig.play(OPEN, 5)
        rig.glide(OPEN, frames, dx=0.1)
        rig.play(shift(OPEN, dx=0.1), 30)
        ends.append(rig.mouse.at[0] - 0.5)
    assert ends[0] > ends[1] * 1.3 > 0


def test_touchpad_click_and_drag():
    rig = Rig(touchpad=True)
    rig.play(OPEN, 10)
    rig.play(LEFT_PINCH, 4)
    rig.glide(LEFT_PINCH, 20, dx=0.15)
    assert rig.names() == ["down"] and rig.mouse.at[0] > 0.55
    rig.play(shift(OPEN, dx=0.15), 3)
    assert rig.names() == ["down", "up"]


def test_changing_mode_lets_go(rig):
    rig.play(LEFT_PINCH, 5)
    rig.settings.touchpad_mode = True
    rig.play(OPEN, 1)
    assert rig.names() == ["down", "up"]


@pytest.mark.parametrize(("dx", "dy"), [(0.1, 0), (-0.1, 0), (0, -0.1), (0, 0.1)])
def test_scroll_goes_every_way(rig, dx, dy):
    rig.play(TWO_FINGERS, 5)
    rig.glide(TWO_FINGERS, 10, dx=dx, dy=dy)
    name = "scroll_sideways" if dx else "scroll"
    assert set(rig.names()) == {name}
    # Right and up are positive wheel amounts.
    assert total(rig, name) == pytest.approx((dx or -dy) * 40)


@pytest.mark.parametrize("dy", [-0.1, 0.1])
def test_zoom_in_and_out(rig, dy):
    rig.play(RING_PINCH, 4)
    rig.glide(RING_PINCH, 10, dy=dy)
    rig.play(shift(OPEN, dy=dy), 3)
    assert set(rig.names()) == {"zoom"}
    assert total(rig, "zoom") == pytest.approx(-dy * 30)  # up zooms in


@pytest.mark.parametrize(
    ("points", "expected"), [(THREE_FINGERS, "search"), (FOUR_SWIPE, "notifications")]
)
def test_a_quick_tap_opens_a_panel(rig, points, expected):
    rig.play(OPEN, 5)
    rig.play(points, 8)
    rig.play(OPEN, 5)
    assert rig.names() == [expected]


def test_a_long_hold_is_not_a_tap(rig):
    rig.play(OPEN, 5)
    rig.play(THREE_FINGERS, 30)
    rig.play(OPEN, 5)
    assert rig.names() == []


def test_a_swipe_is_not_a_tap(rig):
    rig.play(OPEN, 5)
    rig.play(THREE_FINGERS, 4)
    rig.glide(THREE_FINGERS, 4, dy=0.06)
    rig.play(shift(OPEN, dy=0.06), 5)
    assert rig.names() == []


def test_opening_a_fist_is_not_a_tap(rig):
    rig.play(FIST, 5)
    rig.play(THREE_FINGERS, 5)
    rig.play(OPEN, 5)
    assert rig.names() == []


def test_taps_can_be_turned_off():
    rig = Rig(taps=False)
    rig.play(OPEN, 5)
    rig.play(THREE_FINGERS, 8)
    rig.play(OPEN, 5)
    assert rig.names() == []


@pytest.mark.parametrize(("dx", "expected"), [(0.2, True), (-0.2, False)])
def test_media_swipe_changes_the_track_once(dx, expected):
    rig = Rig(media_swipes=True)
    rig.play(THREE_FINGERS, 5)
    rig.glide(THREE_FINGERS, 10, dx=dx)
    rig.play(shift(OPEN, dx=dx), 5)
    assert rig.actions() == [("change_track", expected)]


def test_media_swipe_steps_the_volume_while_moving():
    rig = Rig(media_swipes=True)
    rig.play(THREE_FINGERS, 5)
    rig.glide(THREE_FINGERS, 20, dy=-0.24)
    ups = rig.actions()
    assert ups[0] == ("change_volume", True) and len(ups) >= 3 and len(set(ups)) == 1
    rig.glide(shift(THREE_FINGERS, dy=-0.24), 10, dy=0.12)
    assert ("change_volume", False) in rig.actions()
    assert "switch_app" not in rig.names() and "task_view" not in rig.names()


def test_a_wobbling_little_finger_neither_flickers_nor_taps(rig):
    from hands import little_bent

    rig.play(OPEN, 5)
    rig.play(little_bent(0.495), 5)
    states = []
    for i in range(90):  # three seconds of the little finger wobbling around its limit
        rig.play(little_bent(0.465 if (i // 4) % 2 else 0.495))
        states.append(rig.controller.state)
    assert rig.names() == []
    assert set(states) == {"swipe: move your hand"}


def test_raising_the_little_finger_ends_three_fingers(rig):
    from hands import little_bent

    rig.play(OPEN, 5)
    rig.play(little_bent(0.495), 30)
    rig.play(little_bent(0.42, OPEN), 5)
    assert rig.controller.state == "moving"
