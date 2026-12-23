import sys

import pytest

from handmouse.cameras import MAX_CAMERAS, camera_choices, camera_names
from handmouse.settings import Settings


def test_choices_show_each_camera_by_number_and_name():
    assert camera_choices(["Built-in", "USB"], 1) == [(0, "0: Built-in"), (1, "1: USB")]


def test_a_camera_without_a_name_gets_its_number():
    assert camera_choices(["", "USB"], 0)[0] == (0, "0: Camera 0")


def test_numbers_are_offered_when_names_cannot_be_read():
    choices = camera_choices([], 0)
    assert len(choices) == MAX_CAMERAS and choices[3] == (3, "Camera 3")


def test_the_saved_camera_stays_listed_when_unplugged():
    assert camera_choices(["Built-in"], 2)[-1] == (2, "2: not connected")


@pytest.mark.skipif(sys.platform != "win32", reason="DirectShow is Windows only")
def test_reading_names_twice_gives_the_same_list():
    first = camera_names()
    assert all(isinstance(name, str) for name in first)
    assert camera_names() == first


def test_camera_numbers_above_nine_are_kept(tmp_path):
    path = tmp_path / "settings.json"
    Settings(camera_index=12).save(path)
    assert Settings.load(path).camera_index == 12
