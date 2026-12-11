"""
drivers/pico/inputs.py - Go, Stop, E-stop sense and the selectors.
External 10k pull-ups, so no internal pull resistors. Each input's
"active" pin level comes from config.py.
"""

from machine import Pin

from drivers.inputs import InputsBase


class PicoInputs(InputsBase):
    def __init__(self, pin_numbers, active_levels, cycle_targets,
                 fire_select_active_means, debounce_ms):
        """pin_numbers / active_levels: dicts keyed go, stop, estop, sel_a, sel_b, fire_select."""
        super().__init__(cycle_targets, fire_select_active_means, debounce_ms)
        self._pins = {}
        for name, number in pin_numbers.items():
            self._pins[name] = Pin(number, Pin.IN)
        self._levels = active_levels
        self._prime()

    def _read_active(self, name):
        return self._pins[name].value() == self._levels[name]
