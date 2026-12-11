"""
sim/display.py - simulated screen. Records the drawing calls that make up
the current picture (anything fully painted over is dropped, so memory
stays bounded on long runs) and counts calls so tests can check that only
changed parts are redrawn.
"""

from drivers.display import DisplayBase, FONT_PX


def _bounds(op):
    if op[0] == "rect":
        return op[1], op[2], op[3], op[4]
    _, s, x, y, _, scale = op
    return x, y, len(s) * FONT_PX * scale, FONT_PX * scale


def _inside(op, x, y, w, h):
    ox, oy, ow, oh = _bounds(op)
    return x <= ox and y <= oy and ox + ow <= x + w and oy + oh <= y + h


class SimDisplay(DisplayBase):
    def __init__(self, world, width=480, height=320, echo=False):
        self.width = width
        self.height = height
        self._world = world
        self._echo = echo
        self.frame = []          # drawing calls making up the current picture
        self.op_count = 0        # total calls ever (for redraw tests)
        self.full_redraws = 0

    def fill_rect(self, x, y, w, h, color):
        if x == 0 and y == 0 and w >= self.width and h >= self.height:
            self.frame = []
            self.full_redraws += 1
        else:
            self.frame = [op for op in self.frame if not _inside(op, x, y, w, h)]
        self.frame.append(("rect", x, y, w, h, color))
        self.op_count += 1

    def text(self, s, x, y, color, scale=1, bg=None):
        self.frame.append(("text", s, x, y, color, scale))
        self.op_count += 1
        if self._echo:
            self._world.log("lcd: '{}'".format(s))

    def texts(self):
        """All text currently visible on screen."""
        return [op[1] for op in self.frame if op[0] == "text"]
