"""sim/clearpath.py - simulated ClearPath servo."""

from drivers.clearpath import ClearPathBase


class SimClearPath(ClearPathBase):
    def __init__(self, world, position_inputs, rest_position, hlfb_settle_ms):
        super().__init__(position_inputs, rest_position, hlfb_settle_ms)
        self._world = world
        self._write_enable(False)
        self._write_inputs(*position_inputs[rest_position])

    def _write_enable(self, on):
        self._world.enable_pin = on
        self._world.update()

    def _write_inputs(self, a, b):
        self._world.ab = (a, b)
        self._world.update()

    def _read_hlfb_asserted(self):
        self._world.update()
        return self._world.hlfb_asserted()
