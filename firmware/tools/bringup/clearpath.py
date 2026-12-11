"""
tools/bringup/clearpath.py - ClearPath homing and each position.

Do this AFTER the motor is set up in MSP (4-Position, Home to Hard Stop).
Remove the ProMag and keep clear of the arm. Measures the homing and move
times so you can set HOMING_TIMEOUT_S and MOVE_TIMEOUT_S.
"""

import config
import pins
from drivers.pico.clearpath import PicoClearPath
from tools.bringup.common import ask_yes, banner, note, power_up_fixture, wait_enter
from util import timebase


def _wait_ready(motor, timeout_s):
    start = timebase.now_ms()
    while timebase.elapsed_ms(start) < timebase.ms(timeout_s):
        if motor.is_ready():
            return timebase.elapsed_ms(start) / 1000
        timebase.sleep_ms(10)
    return None


def run():
    banner("ClearPath motor")
    motor = PicoClearPath(pins.CLEARPATH_ENABLE, pins.CLEARPATH_INPUT_A, pins.CLEARPATH_INPUT_B,
                          pins.CLEARPATH_HLFB, config.HLFB_ASSERTED_LEVEL,
                          config.POSITION_INPUTS, config.POS_REST, config.HLFB_SETTLE_MS)
    if motor._read_hlfb_asserted():
        print("HLFB reads ASSERTED with the motor off: HLFB_ASSERTED_LEVEL is probably")
        print("backwards, or the divider is miswired. Fix before continuing.")
        return
    wait_enter("ProMag removed and arm area clear?")
    relay = power_up_fixture()
    try:
        motor.enable()
        print("Enabled: homing (up to 60 s)...")
        homing = _wait_ready(motor, 60)
        if homing is None:
            print("Homing never finished. Check MSP mode/homing settings, the hard stop,")
            print("and HLFB_ASSERTED_LEVEL (if the motor visibly homed, it is backwards).")
            return
        print("Homed in {:.1f} s.".format(homing))
        ask_yes("Is the arm at rest (10 deg left of vertical)?")
        moves = []
        for pos, label in ((config.POS_COCK_1, "cock 1"), (config.POS_REST, "rest"),
                           (config.POS_COCK_2, "cock 2"), (config.POS_REST, "rest")):
            wait_enter("Move to {} (position {})?".format(label, pos))
            motor.move_to(pos)
            t = _wait_ready(motor, 30)
            if t is None:
                print("  Move did not finish in 30 s (motor fault?).")
                return
            moves.append(t)
            print("  done in {:.2f} s".format(t))
        print("\nSuggested settings (about 2x the measured times):")
        note("HOMING_TIMEOUT_S", round(homing * 2 + 1, 1), "measured {:.1f} s".format(homing))
        note("MOVE_TIMEOUT_S", round(max(moves) * 2 + 0.5, 1),
             "slowest move {:.2f} s".format(max(moves)))
    finally:
        motor.disable()
        relay.off()


if __name__ == "__main__":
    run()
