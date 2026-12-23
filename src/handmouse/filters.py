"""Smoothing for noisy hand positions."""

from __future__ import annotations

import math


def _alpha(cutoff: float, dt: float) -> float:
    tau = 1.0 / (2.0 * math.pi * cutoff)
    return 1.0 / (1.0 + tau / dt)


class OneEuroFilter:
    """One Euro filter: steady when the hand is still, quick when it moves.

    See Casiez, Roussel and Vogel, "1 Euro Filter" (CHI 2012).
    """

    def __init__(self, min_cutoff: float = 1.0, beta: float = 5.0, d_cutoff: float = 1.0) -> None:
        self.min_cutoff = min_cutoff
        self.beta = beta
        self.d_cutoff = d_cutoff
        self.reset()

    def reset(self) -> None:
        self._value: float | None = None
        self._speed = 0.0
        self._time = 0.0

    def __call__(self, value: float, now: float) -> float:
        if self._value is None:
            self._value, self._time = value, now
            return value
        dt = max(now - self._time, 1e-3)
        speed = (value - self._value) / dt
        self._speed += _alpha(self.d_cutoff, dt) * (speed - self._speed)
        cutoff = self.min_cutoff + self.beta * abs(self._speed)
        self._value += _alpha(cutoff, dt) * (value - self._value)
        self._time = now
        return self._value
