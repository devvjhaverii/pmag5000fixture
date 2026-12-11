"""
tools/bringup/display.py - the ILI9488 screen: orientation, colors, text.

If the screen stays white/blank: check VCC (see the spec: 5 V only if the
U1 regulator is fitted), the SPI wiring, and try a lower DISPLAY_SPI_BAUD.
"""

import config
import pins
from drivers.pico.ili9488 import PicoDisplay
from drivers.pico.spibus import SpiBus
from machine import Pin
from tools.bringup.common import ask_yes, banner, note, wait_enter

WHITE = (255, 255, 255)
BLACK = (0, 0, 0)


def run():
    banner("Display")
    Pin(pins.TOUCH_CS, Pin.OUT, value=1)            # keep touch off the bus
    bus = SpiBus(pins.SPI_ID, pins.SPI_SCK, pins.SPI_MOSI, pins.SPI_MISO)
    chosen = None
    for rotation in (1, 3, 0, 2):
        d = PicoDisplay(bus, pins.LCD_CS, pins.LCD_DC, config.DISPLAY_SPI_BAUD,
                        rotation, config.DISPLAY_BGR)
        d.fill(BLACK)
        d.fill_rect(0, 0, 60, 60, WHITE)            # marks the top-left corner
        d.text("ROTATION {}".format(rotation), 80, 20, WHITE, 3, BLACK)
        d.text("Top-left = white square", 80, 60, WHITE, 2, BLACK)
        if rotation in (1, 3) and ask_yes(
                "Rotation {}: text upright, landscape, square top-left (header on the right)?"
                .format(rotation)):
            chosen = rotation
            break
        if rotation in (0, 2):
            wait_enter("Rotation {} (portrait, not used by the fixture)".format(rotation))
    if chosen is None:
        print("No landscape rotation looked right; see MADCTL in drivers/pico/ili9488.py.")
        return
    if chosen != config.DISPLAY_ROTATION:
        note("DISPLAY_ROTATION", chosen, "upright landscape")
    d.fill(BLACK)
    for i, (name, color) in enumerate((("RED", (255, 0, 0)), ("GREEN", (0, 255, 0)),
                                       ("BLUE", (0, 0, 255)))):
        d.fill_rect(20 + i * 150, 60, 130, 130, color)
        d.text(name, 20 + i * 150, 200, WHITE, 2, BLACK)
    if not ask_yes("Does each block match its label?"):
        note("DISPLAY_BGR", not config.DISPLAY_BGR, "red and blue were swapped")
    d.fill(BLACK)
    for i, scale in enumerate((1, 2, 3, 5)):
        d.text("Scale {} 0123".format(scale), 10, 10 + i * 60, WHITE, scale, BLACK)
    ask_yes("Is the text crisp at every size?")


if __name__ == "__main__":
    run()
