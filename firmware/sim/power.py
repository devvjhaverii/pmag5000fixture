"""sim/power.py - simulated relay box."""

from drivers.power import PowerRelayBase


class SimPowerRelay(PowerRelayBase):
    def __init__(self, world):
        super().__init__()
        self._world = world
        self.off()

    def _write(self, on):
        self._world.relay_on = on
        self._world.log("relay box: {}".format("ON" if on else "OFF"))
        self._world.update()
