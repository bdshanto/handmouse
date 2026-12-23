import pytest
from hands import FIST, LEFT_PINCH, OPEN, RIGHT_PINCH, TWO_FINGERS, hand

from handmouse.gestures import read_pose


def test_poses_are_told_apart():
    poses = {
        name: read_pose(points, 1.0)
        for name, points in {
            "open": OPEN,
            "left": LEFT_PINCH,
            "right": RIGHT_PINCH,
            "fist": FIST,
            "two": TWO_FINGERS,
        }.items()
    }
    assert [n for n, p in poses.items() if p.is_fist] == ["fist"]
    assert [n for n, p in poses.items() if p.is_two_fingers] == ["two"]
    assert poses["left"].index_pinch < 0.15 < poses["left"].middle_pinch
    assert poses["right"].middle_pinch < 0.15 < poses["right"].index_pinch
    assert poses["open"].index_pinch > 0.5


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
