"""
drivers/pico/solenoids.py - the four solenoid MOSFET gates.

All timing and the hard on-time limit live in SolenoidBankBase; this file
only switches pins. Every gate is set LOW the moment its pin is created.
"""

from machine import Pin

from drivers.solenoids import SolenoidBankBase


class PicoSolenoidBank(SolenoidBankBase):
    def __init__(self, pin_numbers, max_on_s):
        """pin_numbers: {"main_front": 0, "main_back": 1, "safety_on": 2, "safety_off": 3}"""
        super().__init__(max_on_s)
        self._pins = {}
        for name, number in pin_numbers.items():
            self._pins[name] = Pin(number, Pin.OUT, value=0)
        self.all_off()

    def _write(self, name, energized):
        self._pins[name].value(1 if energized else 0)
