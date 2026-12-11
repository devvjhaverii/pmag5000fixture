"""
tools/svg_canvas.py - a laptop-only canvas that turns drawing calls into
SVG, for previewing screens in a browser. Text uses a monospace font
stretched to the exact 8x8-font width, so layouts match the real screen;
the letter shapes are only approximate.
"""

from drivers.display import FONT_PX


def _rgb(c):
    return "rgb({},{},{})".format(*c)


def _esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


class SvgCanvas:
    width = 480
    height = 320

    def __init__(self):
        self.parts = []

    def fill_rect(self, x, y, w, h, color):
        self.parts.append('<rect x="{}" y="{}" width="{}" height="{}" fill="{}"/>'.format(
            x, y, w, h, _rgb(color)))

    def text(self, s, x, y, color, scale=1, bg=None):
        size = FONT_PX * scale
        self.parts.append(
            '<text x="{}" y="{}" font-family="monospace" font-size="{}" font-weight="bold" '
            'fill="{}" textLength="{}" lengthAdjust="spacingAndGlyphs" '
            'dominant-baseline="text-before-edge">{}</text>'.format(
                x, y, size * 1.15, _rgb(color), len(s) * size, _esc(s)))

    def fill(self, color):
        self.fill_rect(0, 0, self.width, self.height, color)

    def svg(self):
        return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 480 320" '
                'width="480" height="320">' + "".join(self.parts) + "</svg>")
