"""A fake camera and tracker for the engine and window tests."""

import time
from types import SimpleNamespace

from hands import LEFT_PINCH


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
