"""
drivers/pico/clearpath.py - ClearPath Enable / Input A / Input B (through
low-side MOSFETs, so a HIGH pin = input asserted) and HLFB (through the
divider, read on a plain input with no internal pull resistor).
"""

from machine import Pin

from drivers.clearpath import ClearPathBase


class PicoClearPath(ClearPathBase):
    def __init__(self, enable_pin, a_pin, b_pin, hlfb_pin, hlfb_asserted_level,
                 position_inputs, rest_position, hlfb_settle_ms):
        # Pins first, all LOW (motor disabled, Position 1 selected).
        self._enable = Pin(enable_pin, Pin.OUT, value=0)
        self._a = Pin(a_pin, Pin.OUT, value=0)
        self._b = Pin(b_pin, Pin.OUT, value=0)
        self._hlfb = Pin(hlfb_pin, Pin.IN)
        self._hlfb_level = hlfb_asserted_level
        super().__init__(position_inputs, rest_position, hlfb_settle_ms)

    def _write_enable(self, on):
        self._enable.value(1 if on else 0)

    def _write_inputs(self, a, b):
        self._a.value(a)
        self._b.value(b)

    def _read_hlfb_asserted(self):
        return self._hlfb.value() == self._hlfb_level
