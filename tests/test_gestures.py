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
)

from handmouse import gestures
from handmouse.gestures import read_pose


@pytest.mark.parametrize(
    ("points", "shape"),
    [
        (OPEN, gestures.NO_SHAPE),
        (LEFT_PINCH, gestures.NO_SHAPE),
        (RIGHT_PINCH, gestures.NO_SHAPE),
        (RING_PINCH, gestures.NO_SHAPE),
        (FIST, gestures.FIST),
        (TWO_FINGERS, gestures.TWO),
        (THREE_FINGERS, gestures.THREE),
        (FOUR_SWIPE, gestures.FOUR),
    ],
)
def test_shapes_are_told_apart(points, shape):
    assert read_pose(points, 1.0).shape == shape


@pytest.mark.parametrize(
    ("points", "closest"),
    [(LEFT_PINCH, "index_pinch"), (RIGHT_PINCH, "middle_pinch"), (RING_PINCH, "ring_pinch")],
)
def test_pinches_are_told_apart(points, closest):
    pose = read_pose(points, 1.0)
    for name in ("index_pinch", "middle_pinch", "ring_pinch"):
        assert (getattr(pose, name) < 0.15) == (name == closest)


def test_pinch_does_not_depend_on_distance_from_camera():
    near = read_pose(LEFT_PINCH, 1.0)
    far = read_pose([(x * 0.4, y * 0.4) for x, y in LEFT_PINCH], 1.0)
    assert far.index_pinch == pytest.approx(near.index_pinch)


def test_pinching_does_not_move_the_anchor():
    assert read_pose(OPEN).anchor == read_pose(LEFT_PINCH).anchor


def test_anchor_follows_the_hand():
    a, b = read_pose(OPEN).anchor, read_pose(hand(dx=0.1, dy=-0.05)).anchor
    assert (b[0] - a[0], b[1] - a[1]) == pytest.approx((0.1, -0.05))


def test_wrong_number_of_points():
    with pytest.raises(ValueError):
        read_pose(OPEN[:-1])


def test_a_half_bent_little_finger_does_not_flip_three_fingers():
    from hands import little_bent

    three, none = gestures.THREE, gestures.NO_SHAPE
    between = little_bent(0.465)  # just above the "down" limit, but not straight
    assert read_pose(between, 1.0).shape == none  # not enough to start three fingers
    assert read_pose(between, 1.0, three).shape == three  # nor to end them
    assert read_pose(little_bent(0.42), 1.0, three).shape == none  # straight: they end
