"""
drivers/buzzer.py - alarm patterns.

Patterns are (on_ms, off_ms, repeats); repeats 0 = until stop() is called.
The core must never play the buzzer during a cycle, so it cannot be
mistaken for a bang.
"""

from util import timebase

PATTERNS = {
    "fault": (500, 500, 0),
    "estop": (200, 200, 0),
    "complete": (150, 150, 3),
}


class BuzzerBase:
    def __init__(self):
        self._pattern = None
        self._sounding = False
        self._phase_start = 0
        self._beeps = 0

    def _write(self, on):
        raise NotImplementedError

    def play(self, name):
        if name not in PATTERNS:
            raise ValueError("Unknown buzzer pattern: " + str(name))
        self._pattern = PATTERNS[name]
        self._beeps = 0
        self._set(True)

    def stop(self):
        self._pattern = None
        self._set(False)

    def is_playing(self):
        return self._pattern is not None

    def update(self):
        if self._pattern is None:
            return
        on_ms, off_ms, repeats = self._pattern
        t = timebase.elapsed_ms(self._phase_start)
        if self._sounding and t >= on_ms:
            self._set(False)
            self._beeps += 1
            if repeats and self._beeps >= repeats:
                self._pattern = None
        elif not self._sounding and t >= off_ms:
            self._set(True)

    def _set(self, on):
        self._sounding = on
        self._phase_start = timebase.now_ms()
        self._write(on)
