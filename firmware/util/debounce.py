"""
util/debounce.py - filter out switch bounce and sensor flicker.

A Debounced value only changes after the raw reading has held the new
state continuously for `hold_ms`. Used for buttons, switches and IR beams.
"""

from util import timebase


class Debounced:
    def __init__(self, initial, hold_ms):
        self.value = bool(initial)
        self.changed_ms = timebase.now_ms()
        self._hold_ms = hold_ms
        self._candidate = None
        self._candidate_since = 0

    def feed(self, raw):
        """Give it the latest raw reading. Returns True if `value` just changed."""
        raw = bool(raw)
        if raw == self.value:
            self._candidate = None
            return False
        if raw != self._candidate:
            self._candidate = raw
            self._candidate_since = timebase.now_ms()
        if timebase.elapsed_ms(self._candidate_since) >= self._hold_ms:
            self.value = raw
            self._candidate = None
            self.changed_ms = timebase.now_ms()
            return True
        return False

    def held_ms(self):
        """How long the current value has held."""
        return timebase.elapsed_ms(self.changed_ms)
