"""sim/solenoids.py - simulated solenoid bank."""

from drivers.solenoids import SolenoidBankBase


class SimSolenoidBank(SolenoidBankBase):
    def __init__(self, world, max_on_s):
        super().__init__(max_on_s)
        self._world = world
        self.all_off()

    def _write(self, name, energized):
        self._world.update()
        self._world.set_solenoid(name, energized)
