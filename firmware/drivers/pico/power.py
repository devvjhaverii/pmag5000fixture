"""drivers/pico/power.py - relay box control (through E-stop NC #1). Starts OFF."""

from machine import Pin

from drivers.power import PowerRelayBase


class PicoPowerRelay(PowerRelayBase):
    def __init__(self, pin_number):
        self._pin = Pin(pin_number, Pin.OUT, value=0)
        super().__init__()

    def _write(self, on):
        self._pin.value(1 if on else 0)
