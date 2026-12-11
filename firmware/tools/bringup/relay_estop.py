"""
tools/bringup/relay_estop.py - relay box and E-stop.

Checks: the Pico can switch the IPC-5 on through the relay box, the E-stop
cuts it in hardware, and the E-stop sense input sees the press.
Have the IPC-5 plugged into a NORMALLY-OFF outlet, nothing else connected
that can move.
"""

import config
import pins
from machine import Pin
from drivers.pico.power import PicoPowerRelay
from tools.bringup.common import ask_yes, banner, wait_enter
from util import timebase


def run():
    banner("Relay box + E-stop")
    relay = PicoPowerRelay(pins.RELAY_BOX_CONTROL)
    sense = Pin(pins.ESTOP_SENSE, Pin.IN)

    def estop_pressed():
        return sense.value() == config.ESTOP_ACTIVE_LEVEL

    if estop_pressed():
        print("E-stop reads PRESSED. Release it (or check ESTOP_ACTIVE_LEVEL) first.")
        return
    wait_enter("1. Relay OFF now. IPC-5 should be off.")
    relay.on()
    ok1 = ask_yes("2. Relay ON (3.3 V from the Pico). Did the IPC-5 power up?")
    if not ok1:
        print("   If not: check the relay box wiring/polarity; 3.3 V is at the bottom of")
        print("   its trigger range, so it may need 5 V through a MOSFET.")
    print("3. Press the E-stop now (waiting up to 30 s)...")
    end = timebase.now_ms() + 30000
    while not estop_pressed() and timebase.elapsed_ms(end) < 0:
        timebase.sleep_ms(20)
    if estop_pressed():
        relay.off()                      # as the real program does
        print("   E-stop sense: PRESSED (good). Relay request switched OFF.")
        ok2 = ask_yes("   Did the IPC-5 lose power the moment you pressed it?")
    else:
        print("   E-stop sense never changed: check NC contact #2 wiring / ESTOP_ACTIVE_LEVEL.")
        ok2 = False
    wait_enter("4. Release the E-stop.")
    print("   E-stop sense now:", "PRESSED" if estop_pressed() else "released")
    print("   The IPC-5 must stay OFF (the Pico has not re-requested power).")
    relay.off()
    print("\nResult:", "PASS" if (ok1 and ok2) else "CHECK THE NOTES ABOVE")


if __name__ == "__main__":
    run()
