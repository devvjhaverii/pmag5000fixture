"""
tools/bringup/solenoids.py - fires each solenoid once, one at a time.

Needs the relay box and IPC-5 (they power the 12 V and 6 V rails). Keep
fingers clear. Pulse lengths come from config.py.
"""

import config
import pins
from drivers.pico.solenoids import PicoSolenoidBank
from tools.bringup.common import ask_yes, banner, power_up_fixture, wait_enter
from util import timebase

ORDER = (("safety_on", "side solenoid 1 (safety ON)", config.SAFETY_PULSE_S),
         ("safety_off", "side solenoid 2 (safety OFF)", config.SAFETY_PULSE_S),
         ("main_front", "main solenoid FRONT", config.FIRE_PULSE_S),
         ("main_back", "main solenoid BACK", config.FIRE_PULSE_S))


def run():
    banner("Solenoids")
    bank = PicoSolenoidBank({
        "main_front": pins.MAIN_SOLENOID_FRONT, "main_back": pins.MAIN_SOLENOID_BACK,
        "safety_on": pins.SIDE_SOLENOID_SAFETY_ON, "safety_off": pins.SIDE_SOLENOID_SAFETY_OFF,
    }, config.SOLENOID_MAX_ON_S)
    print("Tip: with a multimeter across each MOSFET (drain to source) while it is")
    print("on, a reading well under 0.2 V means the gate drive is fine.\n")
    relay = power_up_fixture()
    results = []
    try:
        for name, label, seconds in ORDER:
            wait_enter("Fire {} for {} s?".format(label, seconds))
            bank.pulse(name, seconds)
            while bank.is_on(name):
                bank.update()
                timebase.sleep_ms(5)
            results.append((label, ask_yes("  Did it move, then return?")))
    finally:
        bank.all_off()
        relay.off()
    print("")
    for label, ok in results:
        print("  {:32s} {}".format(label, "OK" if ok else "CHECK"))
    print("If one moved weakly: check its supply voltage under load and the gate drive.")


if __name__ == "__main__":
    run()
