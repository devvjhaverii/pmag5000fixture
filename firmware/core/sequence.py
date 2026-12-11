"""
core/sequence.py - ONE test cycle: the eleven steps from the spec.

Read run() top to bottom: it is the cycle, in order. Every wait hands
control back to the main loop, so Stop and E-stop are always checked.
Any failed check raises CycleFault; the state machine pauses the run.
Step 11 (counting) happens in the state machine when run() finishes.

Continued presence (SR-003-A): once a hub has passed its hold check, its
beam must STAY broken until the moment of firing, or the cycle faults
with beamN_lost.
"""

from util import timebase
from core.faults import CycleFault
from core.waits import wait, wait_until

STEP_NAMES = {
    1: "Safety on",
    2: "Cock 1",
    3: "Release 1",
    4: "Check hub 1",
    5: "Cock 2",
    6: "Release 2",
    7: "Check hub 2",
    8: "Safety off",
    9: "Fire",
    10: "Verify shot",
    11: "Count",
}


class CycleSequence:
    def __init__(self, hw, cfg, fire_side):
        self.hw = hw
        self.cfg = cfg
        self.fire_side = fire_side      # "front" or "back"
        self.step = 0
        self._watched_beams = []        # beams that must stay broken

    def step_name(self):
        return STEP_NAMES.get(self.step, "")

    # ------------------------------------------------------------------
    # The cycle
    # ------------------------------------------------------------------
    def run(self):
        c = self.cfg

        self.step = 1                                   # Safety on
        yield from self._pulse("safety_on", c.SAFETY_PULSE_S)

        self.step = 2                                   # Cock 1
        yield from self._move(c.POS_COCK_1)
        self.step = 3                                   # Release 1
        yield from self._move(c.POS_REST)
        self.step = 4                                   # Check hub 1
        yield from self._check_hub("beam1")

        self.step = 5                                   # Cock 2
        yield from self._move(c.POS_COCK_2)
        self.step = 6                                   # Release 2
        yield from self._move(c.POS_REST)
        self.step = 7                                   # Check hub 2
        yield from self._check_hub("beam2")

        self.step = 8                                   # Safety off
        yield from self._pulse("safety_off", c.SAFETY_PULSE_S)

        self.step = 9                                   # Fire
        fired_ms = self._fire()
        self.step = 10                                  # Verify shot
        yield from self._verify_shot(fired_ms)

        self.step = 11                                  # Count (state machine)

    # ------------------------------------------------------------------
    # Building blocks
    # ------------------------------------------------------------------
    def _guard(self):
        """Checked on every loop pass while the cycle runs."""
        for beam in self._watched_beams:
            if not self.hw.beams.is_broken(beam):
                raise CycleFault(beam + "_lost")
        if self.hw.solenoids.limit_trips:
            raise CycleFault("solenoid_limit")

    def _settle(self):
        yield from wait(self.cfg.SETTLE_S, self._guard)

    def _pulse(self, solenoid, seconds):
        self.hw.solenoids.pulse(solenoid, seconds)
        yield from wait_until(lambda: not self.hw.solenoids.is_on(solenoid),
                              seconds + 1.0, "solenoid_limit", self._guard)
        yield from self._settle()

    def _move(self, position):
        self.hw.motor.move_to(position)
        yield from wait_until(self.hw.motor.is_ready, self.cfg.MOVE_TIMEOUT_S,
                              "motor_timeout", self._guard)
        yield from self._settle()

    def _check_hub(self, beam):
        """The beam must break, then stay broken for BEAM_HOLD_S."""
        beams = self.hw.beams
        yield from wait_until(lambda: beams.is_broken(beam), self.cfg.BEAM_BREAK_TIMEOUT_S,
                              beam + "_never_broke", self._guard)
        start = timebase.now_ms()
        while timebase.elapsed_ms(start) < timebase.ms(self.cfg.BEAM_HOLD_S):
            if not beams.is_broken(beam):
                raise CycleFault(beam + "_cleared_early")
            self._guard()
            yield
        self._watched_beams.append(beam)

    def _fire(self):
        self._watched_beams = []        # the hubs are about to leave
        self.hw.mic.arm()
        self.hw.solenoids.pulse("main_" + self.fire_side, self.cfg.FIRE_PULSE_S)
        return timebase.now_ms()

    def _verify_shot(self, fired_ms):
        """Both beams must clear within BEAMS_CLEAR_WINDOW_S and the mic
        must hear the bang within BANG_WINDOW_S, both timed from firing."""
        c = self.cfg
        hw = self.hw
        clear_window = timebase.ms(c.BEAMS_CLEAR_WINDOW_S)
        bang_window = timebase.ms(c.BANG_WINDOW_S)
        longest = max(clear_window, bang_window)
        cleared_after = None

        while timebase.elapsed_ms(fired_ms) < longest:
            both_clear = not hw.beams.is_broken("beam1") and not hw.beams.is_broken("beam2")
            if both_clear and cleared_after is None:
                cleared_after = timebase.elapsed_ms(fired_ms)
            if cleared_after is not None and hw.mic.heard():
                break
            self._guard()
            yield

        heard = hw.mic.heard() and timebase.diff_ms(hw.mic.heard_at_ms(), fired_ms) <= bang_window
        hw.mic.disarm()
        beams_ok = cleared_after is not None and cleared_after <= clear_window

        if not beams_ok:
            one_clear = not hw.beams.is_broken("beam1") or not hw.beams.is_broken("beam2")
            if one_clear:
                raise CycleFault("partial_fire")        # one hub fired (it may still bang)
            if heard:
                raise CycleFault("sensor_disagreement")  # bang, but neither hub moved
            raise CycleFault("no_fire")
        if not heard:
            raise CycleFault("no_bang")

        # Let the fire pulse finish before the next cycle starts.
        solenoid = "main_" + self.fire_side
        yield from wait_until(lambda: not hw.solenoids.is_on(solenoid),
                              c.FIRE_PULSE_S + 1.0, "solenoid_limit", self._guard)
        yield from self._settle()
