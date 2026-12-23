import ctypes
import json
import zipfile

import pytest

from handmouse import model, mouse
from handmouse.filters import OneEuroFilter
from handmouse.settings import Settings


def test_filter_reduces_jitter_and_reaches_the_target():
    smooth = OneEuroFilter(min_cutoff=1.0)
    out = [smooth(0.5 + (0.004 if i % 2 else -0.004), i / 30) for i in range(60)]
    assert max(out[30:]) - min(out[30:]) < 0.004
    for i in range(60, 120):
        value = smooth(0.9, i / 30)
    assert value == pytest.approx(0.9, abs=0.005)


def test_settings_round_trip(tmp_path):
    path = tmp_path / "new" / "settings.json"
    Settings(camera_index=2, speed=2.5, always_on_top=False).save(path)
    assert Settings.load(path) == Settings(camera_index=2, speed=2.5, always_on_top=False)


@pytest.mark.parametrize("text", ["", "[]", "{", '{"speed": 99, "pinch": "x", "extra": 1}'])
def test_bad_settings_fall_back(tmp_path, text):
    path = tmp_path / "settings.json"
    path.write_text(text)
    assert Settings.load(path) == Settings()


def test_settings_types(tmp_path):
    path = tmp_path / "settings.json"
    path.write_text(json.dumps({"camera_index": 1.0, "speed": 2}))
    loaded = Settings.load(path)
    assert isinstance(loaded.camera_index, int) and isinstance(loaded.speed, float)


@pytest.mark.skipif(ctypes.sizeof(ctypes.c_void_p) != 8, reason="64-bit layout")
def test_sendinput_structure_matches_windows():
    assert ctypes.sizeof(mouse._Input) == 40
    assert mouse._Input.data.offset == 8
    assert ctypes.sizeof(mouse._KeyInput) == 24


def test_shortcuts_release_every_key():
    events = [(e.ki.wVk, bool(e.ki.dwFlags & mouse.KEY_UP)) for e in mouse.shortcut(1, 2)]
    assert events == [(1, False), (2, False), (2, True), (1, True)]
    assert mouse.key_event(mouse.VK_LWIN, up=True).ki.dwFlags == 3


def test_negative_wheel_amounts_fit_the_unsigned_field():
    assert mouse.mouse_event(mouse.WHEEL, data=-120).mi.mouseData == 2**32 - 120


def test_whole_steps_keep_the_remainder():
    steps = mouse.WholeSteps(120)
    assert [steps.add(50) for _ in range(5)] == [0, 0, 120, 0, 120]
    assert steps.add(-130) == -120


def test_model_download_is_checked(tmp_path):
    good = tmp_path / "good.zip"
    with zipfile.ZipFile(good, "w") as bundle:
        bundle.writestr("hand_detector.tflite", b"x")
    target = tmp_path / "out" / "hand.task"
    assert model.download_model(target, good.as_uri()) == target
    assert model.is_valid(target)

    bad = tmp_path / "bad.html"
    bad.write_text("<html>error</html>")
    other = tmp_path / "out" / "other.task"
    with pytest.raises(OSError):
        model.download_model(other, bad.as_uri())
    assert [p.name for p in other.parent.iterdir()] == ["hand.task"]


def test_new_shortcuts_release_every_key():
    for keys in ((mouse.VK_LWIN, mouse.VK_S), (mouse.VK_VOLUME_UP,)):
        events = mouse.shortcut(*keys)
        assert [bool(e.ki.dwFlags & mouse.KEY_UP) for e in events] == [False] * len(keys) + [
            True
        ] * len(keys)
    assert mouse.key_event(mouse.VK_MEDIA_NEXT_TRACK).ki.dwFlags == mouse.KEY_EXTENDED
