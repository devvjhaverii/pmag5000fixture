"""
drivers/pico/touch.py - resistive touch controller on the shared SPI bus.

NOT YET TESTED ON HARDWARE. Written for the XPT2046-style controller these
modules commonly use (the board's T_CLK/T_CS/T_DIN/T_DO pins). Commands:
0xB0 = pressure (Z1), 0xD0 and 0x90 = the two position axes, 12-bit
results. Which axis is "x" does not matter: calibration sorts it out.

A press is detected when the pressure reading exceeds TOUCH_Z_THRESHOLD
(tools/bringup/touch.py shows live values to tune it). Several readings
are taken and the median used, to reject noise.
"""

from machine import Pin

from drivers.touch import TouchBase

CMD_Z1 = 0xB0
CMD_X = 0xD0
CMD_Y = 0x90


class PicoTouch(TouchBase):
    def __init__(self, bus, cs_pin, baud, z_threshold, samples):
        super().__init__(requires_calibration=True)
        self._bus = bus
        self._baud = baud
        self._cs = Pin(cs_pin, Pin.OUT, value=1)
        self._z_threshold = z_threshold
        self._samples = max(1, samples)
        self._tx = bytearray(3)
        self._rx = bytearray(3)

    def _read12(self, spi, cmd):
        self._tx[0] = cmd
        spi.write_readinto(self._tx, self._rx)
        return ((self._rx[1] << 8) | self._rx[2]) >> 3

    def read_raw(self):
        """(x, y, z) raw readings, for bring-up and tuning."""
        spi = self._bus.use(self._baud)
        self._cs(0)
        z = self._read12(spi, CMD_Z1)
        x = self._read12(spi, CMD_X)
        y = self._read12(spi, CMD_Y)
        self._cs(1)
        return x, y, z

    def _read_point(self):
        spi = self._bus.use(self._baud)
        self._cs(0)
        try:
            if self._read12(spi, CMD_Z1) < self._z_threshold:
                return None
            xs = [self._read12(spi, CMD_X) for _ in range(self._samples)]
            ys = [self._read12(spi, CMD_Y) for _ in range(self._samples)]
        finally:
            self._cs(1)
        xs.sort()
        ys.sort()
        mid = self._samples // 2
        return (xs[mid], ys[mid])
