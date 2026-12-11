"""sim/buzzer.py - simulated buzzer: records its state, logs changes."""

from drivers.buzzer import BuzzerBase


class SimBuzzer(BuzzerBase):
    def __init__(self, world):
        super().__init__()
        self._world = world
        self.sounding = False

    def _write(self, on):
        if on != self.sounding:
            self._world.log("buzzer: {}".format("on" if on else "off"))
        self.sounding = on
