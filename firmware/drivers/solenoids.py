"""
drivers/solenoids.py - the four solenoids and their hard on-time limit.

All the safety logic lives in SolenoidBankBase, so the simulated and the
real solenoids behave identically. A subclass only says how to switch one
output, in `_write`.

Rule enforced here: no solenoid stays energized longer than
SOLENOID_MAX_ON_S, whatever the rest of the code does. A forced shut-off
is recorded in `limit_trips` so the core can raise a fault.
"""

from util import timebase

NAMES = ("main_front", "main_back", "safety_on", "safety_off")


class SolenoidBankBase:
    def __init__(self, max_on_s):
        self._max_on_ms = timebase.ms(max_on_s)
        self._on_since = {}     # name -> time energized (only while on)
        self._pulse_ms = {}     # name -> requested pulse length
        self.limit_trips = []   # names forced off by the hard limit

    # ---- subclass hook --------------------------------------------------
    def _write(self, name, energized):
        raise NotImplementedError

    # ---- public API -----------------------------------------------------
    def pulse(self, name, seconds):
        """Energize `name` for `seconds`; update() turns it off."""
        self.on(name)
        self._pulse_ms[name] = timebase.ms(seconds)

    def on(self, name):
        """Energize with no planned end (the hard limit still applies)."""
        self._check(name)
        if name not in self._on_since:
            self._on_since[name] = timebase.now_ms()
        self._pulse_ms.pop(name, None)
        self._write(name, True)

    def off(self, name):
        self._check(name)
        self._write(name, False)
        self._on_since.pop(name, None)
        self._pulse_ms.pop(name, None)

    def all_off(self):
        for name in NAMES:
            self.off(name)

    def is_on(self, name):
        return name in self._on_since

    def any_on(self):
        return len(self._on_since) > 0

    def update(self):
        """Call every loop pass: ends pulses and enforces the hard limit."""
        for name in list(self._on_since):
            on_for = timebase.elapsed_ms(self._on_since[name])
            pulse = self._pulse_ms.get(name)
            if pulse is not None and on_for >= pulse:
                self.off(name)
            elif on_for >= self._max_on_ms:
                self.off(name)
                self.limit_trips.append(name)

    def _check(self, name):
        if name not in NAMES:
            raise ValueError("Unknown solenoid: " + str(name))
