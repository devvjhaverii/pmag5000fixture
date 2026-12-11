"""
drivers/beams.py - the two IR break beams (hub 1 and hub 2), debounced.

A subclass only reports the raw "is this beam broken right now" reading;
this base filters vibration flicker with BEAM_DEBOUNCE_MS.
"""

from util.debounce import Debounced

BEAMS = ("beam1", "beam2")


class BeamsBase:
    def __init__(self, debounce_ms):
        self._debounce_ms = debounce_ms
        self._beams = {}

    # ---- subclass hook --------------------------------------------------
    def _read_raw_broken(self, beam):
        raise NotImplementedError

    # ---- public API -----------------------------------------------------
    def _prime(self):
        """Subclasses call this at the end of __init__."""
        for beam in BEAMS:
            self._beams[beam] = Debounced(self._read_raw_broken(beam), self._debounce_ms)

    def update(self):
        for beam in BEAMS:
            self._beams[beam].feed(self._read_raw_broken(beam))

    def is_broken(self, beam):
        return self._beams[beam].value

    def held_ms(self, beam):
        """How long the beam has been in its current state."""
        return self._beams[beam].held_ms()
