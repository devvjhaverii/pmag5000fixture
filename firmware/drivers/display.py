"""
drivers/display.py - the screen as a simple canvas.

A display driver only has to do two things:
  fill_rect(x, y, w, h, color)
  text(string, x, y, color, scale, bg) - 8x8 font, each pixel drawn scale x scale;
                                         bg (optional) paints the gaps too, which
                                         lets the real driver send one fast block
Colors are (r, g, b) tuples, 0-255. Everything else (layouts, buttons,
redrawing only what changed) lives in the ui/ package.

The 8x8 font matches MicroPython's built-in framebuf font, so a character
is 8*scale pixels wide and tall.
"""

FONT_PX = 8


class DisplayBase:
    width = 480
    height = 320

    def fill_rect(self, x, y, w, h, color):
        raise NotImplementedError

    def text(self, s, x, y, color, scale=1, bg=None):
        raise NotImplementedError

    def fill(self, color):
        self.fill_rect(0, 0, self.width, self.height, color)


def text_width(s, scale):
    return len(s) * FONT_PX * scale
