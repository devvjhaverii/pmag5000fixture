"""
drivers/pico/beams.py - IR receivers (open-collector, external 10k pull-ups
to 3.3 V, so no internal pull resistors). Debouncing is in BeamsBase.
"""

from machine import Pin

from drivers.beams import BeamsBase


class PicoBeams(BeamsBase):
    def __init__(self, beam1_pin, beam2_pin, broken_level, debounce_ms):
        super().__init__(debounce_ms)
        self._pins = {"beam1": Pin(beam1_pin, Pin.IN), "beam2": Pin(beam2_pin, Pin.IN)}
        self._broken_level = broken_level
        self._prime()

    def _read_raw_broken(self, beam):
        return self._pins[beam].value() == self._broken_level
