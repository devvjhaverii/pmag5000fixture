"""
drivers/pico/ili9488.py - the 3.5" ILI9488 display over SPI.

NOT YET TESTED ON HARDWARE. Written from the ILI9488's standard command set
(software reset 0x01, sleep out 0x11, pixel format 0x3A, memory access
control 0x36, display on 0x29, column/page address 0x2A/0x2B, memory write
0x2C). Check against the ILI9488 datasheet if the screen stays blank.

Notes:
  * Over SPI the ILI9488 takes 18-bit color: 3 bytes per pixel, the top 6
    bits of each byte used.
  * The RESET pin is tied to 3.3 V, so a software reset is used.
  * DISPLAY_ROTATION picks one of four orientations (memory access control
    values below); tools/bringup/display.py shows all four.
  * If red and blue look swapped, flip DISPLAY_BGR in config.py.
  * Text uses MicroPython's built-in 8x8 framebuf font, scaled up.
"""

import framebuf
from machine import Pin

from drivers.display import DisplayBase, FONT_PX
from util import timebase

# Memory access control (0x36) per rotation; bit 0x08 = BGR order.
# 0: portrait, 1: landscape, 2: portrait flipped, 3: landscape flipped. VERIFY.
MADCTL = {0: 0x40, 1: 0x20, 2: 0x80, 3: 0xE0}
BGR = 0x08


def _rgb18(color):
    r, g, b = color
    return bytes((r & 0xFC, g & 0xFC, b & 0xFC))


class PicoDisplay(DisplayBase):
    def __init__(self, bus, cs_pin, dc_pin, baud, rotation, bgr):
        self._bus = bus
        self._baud = baud
        self._cs = Pin(cs_pin, Pin.OUT, value=1)
        self._dc = Pin(dc_pin, Pin.OUT, value=0)
        if rotation not in MADCTL:
            raise ValueError("DISPLAY_ROTATION must be 0-3")
        self.width, self.height = (480, 320) if rotation in (1, 3) else (320, 480)
        self._init(MADCTL[rotation] | (BGR if bgr else 0))

    # ------------------------------------------------------------------
    # Low-level
    # ------------------------------------------------------------------
    def _command(self, cmd, data=None):
        spi = self._bus.use(self._baud)
        self._cs(0)
        self._dc(0)
        spi.write(bytes((cmd,)))
        if data:
            self._dc(1)
            spi.write(data)
        self._cs(1)

    def _init(self, madctl):
        self._command(0x01)                  # software reset
        timebase.sleep_ms(150)
        self._command(0x11)                  # sleep out
        timebase.sleep_ms(150)
        self._command(0x3A, b"\x66")         # 18 bits per pixel
        self._command(0x36, bytes((madctl,)))
        self._command(0x29)                  # display on
        timebase.sleep_ms(20)

    def _begin_write(self, x, y, w, h):
        """Open a w x h window at (x, y) and leave the bus ready for pixels."""
        x1, y1 = x + w - 1, y + h - 1
        self._command(0x2A, bytes((x >> 8, x & 0xFF, x1 >> 8, x1 & 0xFF)))
        self._command(0x2B, bytes((y >> 8, y & 0xFF, y1 >> 8, y1 & 0xFF)))
        spi = self._bus.use(self._baud)
        self._cs(0)
        self._dc(0)
        spi.write(b"\x2C")
        self._dc(1)
        return spi

    def _end_write(self):
        self._cs(1)

    def _clip(self, x, y, w, h):
        if x < 0:
            w += x
            x = 0
        if y < 0:
            h += y
            y = 0
        w = min(w, self.width - x)
        h = min(h, self.height - y)
        return x, y, w, h

    # ------------------------------------------------------------------
    # Canvas API
    # ------------------------------------------------------------------
    def fill_rect(self, x, y, w, h, color):
        x, y, w, h = self._clip(x, y, w, h)
        if w <= 0 or h <= 0:
            return
        row = _rgb18(color) * w
        spi = self._begin_write(x, y, w, h)
        for _ in range(h):
            spi.write(row)
        self._end_write()

    def text(self, s, x, y, color, scale=1, bg=None):
        max_chars = (self.width - x) // (FONT_PX * scale)
        s = s[:max(0, max_chars)]
        if not s or y + FONT_PX * scale > self.height:
            return
        w = len(s) * FONT_PX
        buf = bytearray(((w + 7) // 8) * FONT_PX)
        fb = framebuf.FrameBuffer(buf, w, FONT_PX, framebuf.MONO_HLSB)
        fb.fill(0)
        fb.text(s, 0, 0, 1)
        if bg is not None:
            self._text_block(fb, w, x, y, color, bg, scale)
        else:
            self._text_runs(fb, w, x, y, color, scale)

    def _text_block(self, fb, w, x, y, color, bg, scale):
        """Fast path: stream the whole text rectangle, background included."""
        fg_px = _rgb18(color) * scale
        bg_px = _rgb18(bg) * scale
        step = 3 * scale
        line = bytearray(w * step)
        spi = self._begin_write(x, y, w * scale, FONT_PX * scale)
        for py in range(FONT_PX):
            for px in range(w):
                i = px * step
                line[i:i + step] = fg_px if fb.pixel(px, py) else bg_px
            for _ in range(scale):
                spi.write(line)
        self._end_write()

    def _text_runs(self, fb, w, x, y, color, scale):
        """Slow path (no background given): draw each run of lit pixels."""
        for py in range(FONT_PX):
            px = 0
            while px < w:
                if fb.pixel(px, py):
                    start = px
                    while px < w and fb.pixel(px, py):
                        px += 1
                    self.fill_rect(x + start * scale, y + py * scale,
                                   (px - start) * scale, scale, color)
                else:
                    px += 1
