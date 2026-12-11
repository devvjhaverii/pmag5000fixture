"""sim/inputs.py - simulated operator controls, driven by the scenario."""

from drivers.inputs import InputsBase
from util import timebase


class SimInputs(InputsBase):
    def __init__(self, world, cycle_targets, fire_select_active_means, debounce_ms):
        super().__init__(cycle_targets, fire_select_active_means, debounce_ms)
        self._world = world
        self._prime()

    def _read_active(self, name):
        w = self._world
        w.update()
        if name == "go":
            return timebase.now_ms() < w.go_held_until
        if name == "stop":
            return w.stop_pressed
        if name == "estop":
            return w.estop_pressed
        if name == "sel_a":
            return w.selector == "left"
        if name == "sel_b":
            return w.selector == "right"
        if name == "fire_select":
            return w.fire_side == self._fire_active_means
        raise ValueError("Unknown input: " + str(name))
