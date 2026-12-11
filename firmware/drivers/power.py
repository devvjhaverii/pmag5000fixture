"""
drivers/power.py - the relay box that powers the IPC-5 (motor + solenoids).

The E-stop sits in series with this control line in hardware, so the
Pico can turn motor power OFF but can never override a pressed E-stop.
"""


class PowerRelayBase:
    def __init__(self):
        self._on = False

    def _write(self, on):
        raise NotImplementedError

    def on(self):
        self._on = True
        self._write(True)

    def off(self):
        self._on = False
        self._write(False)

    def is_on(self):
        """What the Pico is requesting. The E-stop may still be cutting power."""
        return self._on
