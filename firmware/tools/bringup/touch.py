"""
tools/bringup/touch.py - raw touch readings, to set TOUCH_Z_THRESHOLD.
Calibration itself happens on the fixture's screen at first boot.
"""

import config
import pins
from drivers.pico.spibus import SpiBus
from drivers.pico.touch import PicoTouch
from machine import Pin
from tools.bringup.common import banner, note, wait_enter
from util import timebase


def _zs(touch, seconds):
    zs = []
    end = timebase.now_ms() + timebase.ms(seconds)
    while timebase.elapsed_ms(end) < 0:
        x, y, z = touch.read_raw()
        zs.append(z)
        timebase.sleep_ms(20)
    return zs


def run():
    banner("Touch")
    Pin(pins.LCD_CS, Pin.OUT, value=1)               # keep the display off the bus
    bus = SpiBus(pins.SPI_ID, pins.SPI_SCK, pins.SPI_MOSI, pins.SPI_MISO)
    touch = PicoTouch(bus, pins.TOUCH_CS, config.TOUCH_SPI_BAUD,
                      config.TOUCH_Z_THRESHOLD, config.TOUCH_SAMPLES)
    wait_enter("Do NOT touch the screen for 3 s")
    idle = _zs(touch, 3)
    wait_enter("Press firmly with the stylus and hold for 3 s")
    pressed = _zs(touch, 3)
    print("  pressure idle: max {}   pressed: min {}  median {}".format(
        max(idle), min(pressed), sorted(pressed)[len(pressed) // 2]))
    if min(pressed) > max(idle):
        note("TOUCH_Z_THRESHOLD", (max(idle) + min(pressed)) // 2, "between idle and pressed")
    else:
        print("  Idle and pressed overlap: check T_CS/T_DO wiring; press more firmly.")
    wait_enter("Now drag the stylus around for 5 s; x/y should change smoothly")
    end = timebase.now_ms() + 5000
    while timebase.elapsed_ms(end) < 0:
        x, y, z = touch.read_raw()
        if z >= config.TOUCH_Z_THRESHOLD:
            print("  x={:4d} y={:4d} z={:4d}".format(x, y, z))
        timebase.sleep_ms(100)


if __name__ == "__main__":
    run()
