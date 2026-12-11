"""
drivers/pico/spibus.py - the SPI bus shared by the display and the touch
controller. They need different speeds, so each one calls use(baud) before
talking; the bus is only reconfigured when the speed actually changes.
"""

from machine import SPI, Pin


class SpiBus:
    def __init__(self, spi_id, sck, mosi, miso):
        self._id = spi_id
        self._pins = {"sck": Pin(sck), "mosi": Pin(mosi), "miso": Pin(miso)}
        self._baud = None
        self.spi = None

    def use(self, baud):
        if baud != self._baud:
            self.spi = SPI(self._id, baudrate=baud, polarity=0, phase=0,
                           sck=self._pins["sck"], mosi=self._pins["mosi"],
                           miso=self._pins["miso"])
            self._baud = baud
        return self.spi
