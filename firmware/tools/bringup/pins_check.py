"""
tools/bringup/pins_check.py - FIRST TEST: shows every input live.

Press each button, turn each switch, block each beam, press the E-stop,
and watch the readings change. Checks wiring AND the polarity settings
in config.py before anything moves.
"""

import config
import pins
from machine import ADC, Pin
from tools.bringup.common import banner, level_name, watch

INPUTS = (
    ("GO", pins.GO_BUTTON, config.GO_ACTIVE_LEVEL, "PRESSED", "-"),
    ("STOP", pins.STOP_BUTTON, config.STOP_ACTIVE_LEVEL, "PRESSED", "-"),
    ("E-STOP", pins.ESTOP_SENSE, config.ESTOP_ACTIVE_LEVEL, "PRESSED", "ok"),
    ("SEL_A", pins.CYCLE_SELECT_A, config.SELECTOR_ACTIVE_LEVEL, "closed", "open"),
    ("SEL_B", pins.CYCLE_SELECT_B, config.SELECTOR_ACTIVE_LEVEL, "closed", "open"),
    ("FIRE_SEL", pins.FIRE_SELECT, config.FIRE_SELECT_ACTIVE_LEVEL, "closed", "open"),
    ("BEAM1", pins.IR_BEAM_1, config.BEAM_BROKEN_LEVEL, "BROKEN", "clear"),
    ("BEAM2", pins.IR_BEAM_2, config.BEAM_BROKEN_LEVEL, "BROKEN", "clear"),
    ("HLFB", pins.CLEARPATH_HLFB, config.HLFB_ASSERTED_LEVEL, "asserted", "not asserted"),
    ("MIC_DO", pins.MIC_DIGITAL, config.MIC_DIGITAL_ACTIVE_LEVEL, "LOUD", "quiet"),
)


def run(seconds=120):
    banner("Input check: every input, live (Ctrl-C to stop)")
    print("Format: NAME=raw level/meaning. Meanings use the levels in config.py;")
    print("if a meaning is backwards, flip that *_LEVEL setting.\n")
    pin_objs = [(n, Pin(g, Pin.IN), lvl, a, i) for n, g, lvl, a, i in INPUTS]
    adc = ADC(pins.MIC_ANALOG)

    def read():
        parts = ["{}={}/{}".format(n, p.value(), level_name(p.value(), lvl, a, i))
                 for n, p, lvl, a, i in pin_objs]
        parts.append("MIC_AO~{}k".format(adc.read_u16() // 1000))
        return "  ".join(parts)

    watch(read, seconds, period_ms=50)
    print("\nChecks: GO/STOP/E-STOP show PRESSED only while pressed; the selector")
    print("reads LEFT = SEL_A closed, CENTER = both open, RIGHT = SEL_B closed;")
    print("a finger in each beam shows BROKEN; with the motor off HLFB is 'not asserted'.")


if __name__ == "__main__":
    run()
