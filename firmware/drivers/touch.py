"""
drivers/touch.py - resistive touch, reported as one tap per press.

get_tap() returns (x, y) in screen pixels once when a press starts, then
None until the stylus lifts and presses again. get_tap(raw=True) returns
the uncalibrated reading (used by the calibration screen).

A subclass only implements _read_point(): the raw reading while pressed,
else None.
"""

from util import touchcal


class TouchBase:
    def __init__(self, requires_calibration=True):
        self._requires_calibration = requires_calibration
        self._cal = None
        self._was_down = False

    def _read_point(self):
        raise NotImplementedError

    def set_calibration(self, cal):
        self._cal = cal

    def needs_calibration(self):
        return self._requires_calibration and self._cal is None

    def get_tap(self, raw=False):
        point = self._read_point()
        down = point is not None
        tap = point if (down and not self._was_down) else None
        self._was_down = down
        if tap is None or raw or self._cal is None:
            return tap
        return touchcal.apply(self._cal, tap)
