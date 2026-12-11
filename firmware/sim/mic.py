"""sim/mic.py - simulated microphone: loud only while the world's bang lasts."""

from drivers.mic import MicBase

QUIET = 32768
LOUD = QUIET + 20000


class SimMic(MicBase):
    def __init__(self, world, mode, analog_threshold):
        super().__init__(mode, analog_threshold)
        self._world = world

    def _read_digital_active(self):
        self._world.update()
        return self._world.bang_active()

    def _read_analog(self):
        self._world.update()
        return LOUD if self._world.bang_active() else QUIET
