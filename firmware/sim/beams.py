"""sim/beams.py - simulated IR beams: a latched hub breaks its beam."""

from drivers.beams import BeamsBase


class SimBeams(BeamsBase):
    def __init__(self, world, debounce_ms):
        super().__init__(debounce_ms)
        self._world = world
        self._prime()

    def _read_raw_broken(self, beam):
        self._world.update()
        return self._world.hub1 if beam == "beam1" else self._world.hub2
