import time

from engine_fakes import FRAME, Device
from test_controller import FakeMouse

from handmouse.engine import Engine
from handmouse.settings import Settings


def make(open_devices):
    mouse = FakeMouse()
    return mouse, Engine(Settings(), mouse, open_devices, lambda *args: b"picture")


def wait_for(check):
    end = time.monotonic() + 5
    while not check():
        assert time.monotonic() < end, "timed out"
        time.sleep(0.005)


def test_stop_releases_the_button_and_closes_devices():
    camera, tracker = Device(FRAME), Device()
    mouse, engine = make(lambda index, report: (camera, tracker))
    engine.start()
    wait_for(lambda: ("down",) in mouse.events)
    engine.stop()
    assert mouse.events[-1] == ("up",)
    assert camera.closed and tracker.closed and not engine.running
    assert engine.error is None


def test_turning_control_off_releases_the_button():
    mouse, engine = make(lambda index, report: (Device(FRAME), Device()))
    engine.start()
    wait_for(lambda: ("down",) in mouse.events)
    engine.control.clear()
    wait_for(lambda: ("up",) in mouse.events)
    count = len(mouse.events)
    time.sleep(0.05)
    assert len(mouse.events) == count
    engine.stop()


def test_errors_are_reported():
    def fail(index, report):
        raise OSError("no camera")

    _, engine = make(fail)
    engine.start()
    wait_for(lambda: not engine.running)
    assert engine.error == "no camera"


def test_a_preview_never_touches_the_mouse():
    mouse = FakeMouse()
    engine = Engine(
        Settings(), mouse, lambda i, r: (Device(FRAME), Device()), lambda *a: b"", False
    )
    engine.start()
    wait_for(lambda: engine.status.startswith("Mouse control OFF"))
    time.sleep(0.05)
    engine.stop()
    assert mouse.events == []
