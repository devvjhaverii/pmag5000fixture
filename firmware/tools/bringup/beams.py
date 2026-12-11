"""
tools/bringup/beams.py - IR beam pairs. Finds BEAM_BROKEN_LEVEL and checks
alignment (a well-aligned beam never flickers while clear).
"""

import config
import pins
from machine import Pin
from tools.bringup.common import banner, note, wait_enter
from util import timebase


def _sample(pin, seconds):
    """(level seen most, number of changes) over `seconds`."""
    counts = [0, 0]
    changes = 0
    last = pin.value()
    end = timebase.now_ms() + timebase.ms(seconds)
    while timebase.elapsed_ms(end) < 0:
        v = pin.value()
        counts[v] += 1
        if v != last:
            changes += 1
            last = v
        timebase.sleep_ms(2)
    return (1 if counts[1] > counts[0] else 0), changes


def run():
    banner("IR beams")
    for name, gpio in (("beam 1", pins.IR_BEAM_1), ("beam 2", pins.IR_BEAM_2)):
        p = Pin(gpio, Pin.IN)
        wait_enter("{}: leave it CLEAR for 3 s".format(name))
        clear_level, clear_flicker = _sample(p, 3)
        wait_enter("{}: now BLOCK it (finger or the hub) for 3 s".format(name))
        broken_level, broken_flicker = _sample(p, 3)
        print("  clear reads {} ({} flickers), blocked reads {} ({} flickers)".format(
            clear_level, clear_flicker, broken_level, broken_flicker))
        if clear_level == broken_level:
            print("  !! No difference: check power, wiring, the 10k pull-up and alignment.")
            continue
        if broken_level != config.BEAM_BROKEN_LEVEL:
            note("BEAM_BROKEN_LEVEL", broken_level, "measured on " + name)
        else:
            print("  BEAM_BROKEN_LEVEL is correct.")
        if clear_flicker or broken_flicker:
            print("  Flicker seen: improve alignment/mounting (debounce hides only brief noise).")


if __name__ == "__main__":
    run()
