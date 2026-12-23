import time
from types import SimpleNamespace

from hands import LEFT_PINCH
from test_controller import FakeMouse

from handmouse.engine import Engine
from handmouse.settings import Settings


class Device:
    def __init__(self, frame=None):
        self.frame = frame
        self.closed = False

    def read(self):
        time.sleep(0.002)
        return self.frame

    def find(self, frame, now):
        return LEFT_PINCH

    def close(self):
        self.closed = True


FRAME = SimpleNamespace(shape=(480, 480, 3))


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
