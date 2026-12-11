"""
drivers/clearpath.py - the ClearPath servo, seen from the Pico.

The ClearPath runs its own motion profiles (set up in MSP). The Pico only:
  * switches Enable (energize + home),
  * sets Inputs A/B (select a position, which also starts the move),
  * reads HLFB ("move done, no fault").

ClearPathBase holds the logic; a subclass only implements the three
_write/_read hooks.
"""

from util import timebase


class ClearPathBase:
    def __init__(self, position_inputs, rest_position, hlfb_settle_ms):
        self._position_inputs = position_inputs
        self._rest_position = rest_position
        self._hlfb_settle_ms = hlfb_settle_ms
        self._enabled = False
        self._target = None
        self._last_command_ms = timebase.now_ms()

    # ---- subclass hooks -------------------------------------------------
    def _write_enable(self, on):
        raise NotImplementedError

    def _write_inputs(self, a, b):
        raise NotImplementedError

    def _read_hlfb_asserted(self):
        """True when HLFB is conducting (after polarity is applied)."""
        raise NotImplementedError

    # ---- public API -----------------------------------------------------
    def enable(self):
        """Energize the motor. It homes on enable (see HOME_ON_EVERY_ENABLE).

        SAFETY: the rest position is selected BEFORE Enable turns on, so
        re-enabling (after a fault, Disable or E-stop) can never launch a
        move to a cock position left selected on inputs A/B.
        """
        self.move_to(self._rest_position)
        self._enabled = True
        self._write_enable(True)
        self._mark_command()

    def disable(self):
        """De-energize. The shaft becomes free."""
        self._enabled = False
        self._write_enable(False)
        self._mark_command()

    def is_enabled(self):
        return self._enabled

    def move_to(self, position):
        """Select a position (1-4). Changing A/B starts the move."""
        if position not in self._position_inputs:
            raise ValueError("Unknown position: " + str(position))
        a, b = self._position_inputs[position]
        self._write_inputs(a, b)
        self._target = position
        self._mark_command()

    def target(self):
        return self._target

    def is_ready(self):
        """True when enabled, settled since the last command, and HLFB says
        done with no fault. False while homing, moving, disabled or faulted."""
        if not self._enabled:
            return False
        if timebase.elapsed_ms(self._last_command_ms) < self._hlfb_settle_ms:
            return False
        return self._read_hlfb_asserted()

    def _mark_command(self):
        self._last_command_ms = timebase.now_ms()
