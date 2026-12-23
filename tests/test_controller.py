import pytest
from hands import FIST, LEFT_PINCH, OPEN, RIGHT_PINCH, TWO_FINGERS, hand

from handmouse.controller import HandController
from handmouse.gestures import read_pose
from handmouse.settings import Settings


class FakeMouse:
    def __init__(self):
        self.events = []

    def move(self, x, y):
        self.events.append(("move", x, y))

    def left_down(self):
        self.events.append(("down",))

    def left_up(self):
        self.events.append(("up",))

    def right_click(self):
        self.events.append(("right",))

    def scroll(self, notches):
        self.events.append(("scroll", notches))


class Rig:
    """Plays hands into a controller at 30 frames a second."""

    def __init__(self):
        self.mouse = FakeMouse()
        self.controller = HandController(self.mouse, Settings())
        self.now = 100.0

    def play(self, points, frames=1):
        pose = read_pose(points, 1.0) if points else None
        for _ in range(frames):
            self.now += 1 / 30
            self.controller.update(pose, self.now)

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
