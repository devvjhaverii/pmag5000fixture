"""
ui/widgets.py - the building blocks of every screen.

Each widget has a key (its name on the screen), a rectangle it owns, and
a signature: if the signature has not changed since the last draw, the
widget is not redrawn. Every widget fills its whole rectangle before
drawing, so redrawing one never leaves traces behind.
"""

from drivers.display import FONT_PX
from ui import theme

LINE_GAP = 4


def wrap(text, max_chars):
    """Split text into lines of at most max_chars, breaking at spaces."""
    lines = []
    line = ""
    for word in text.split():
        while len(word) > max_chars:            # a word longer than a line
            if line:
                lines.append(line)
                line = ""
            lines.append(word[:max_chars])
            word = word[max_chars:]
        if not line:
            line = word
        elif len(line) + 1 + len(word) <= max_chars:
            line = line + " " + word
        else:
            lines.append(line)
            line = word
    if line:
        lines.append(line)
    return lines


class Widget:
    def __init__(self, key, x, y, w, h):
        self.key = key
        self.x, self.y, self.w, self.h = x, y, w, h

    def bounds(self):
        return (self.x, self.y, self.w, self.h)

    def sig(self):
        raise NotImplementedError

    def draw(self, canvas):
        raise NotImplementedError


class Box(Widget):
    def __init__(self, key, x, y, w, h, color):
        super().__init__(key, x, y, w, h)
        self.color = color

    def sig(self):
        return ("box", self.bounds(), self.color)

    def draw(self, canvas):
        canvas.fill_rect(self.x, self.y, self.w, self.h, self.color)


class Label(Widget):
    """Text in a rectangle. align: left / center / right. wrap=True splits
    long text over several lines; otherwise it is cut to fit."""

    def __init__(self, key, x, y, w, h, text, scale=2, fg=theme.TEXT,
                 bg=theme.BG, align="left", wrap=False):
        super().__init__(key, x, y, w, h)
        self.text = str(text)
        self.scale = scale
        self.fg = fg
        self.bg = bg
        self.align = align
        self.wrap = wrap

    def lines(self):
        max_chars = max(1, self.w // (FONT_PX * self.scale))
        lines = wrap(self.text, max_chars) if self.wrap else [self.text[:max_chars]]
        line_h = FONT_PX * self.scale + LINE_GAP
        max_lines = max(1, (self.h + LINE_GAP) // line_h)
        return lines[:max_lines]

    def sig(self):
        return ("label", self.bounds(), self.text, self.scale, self.fg, self.bg, self.align)

    def draw(self, canvas):
        canvas.fill_rect(self.x, self.y, self.w, self.h, self.bg)
        char = FONT_PX * self.scale
        for i, line in enumerate(self.lines()):
            width = len(line) * char
            if self.align == "center":
                x = self.x + (self.w - width) // 2
            elif self.align == "right":
                x = self.x + self.w - width
            else:
                x = self.x
            canvas.text(line, x, self.y + i * (char + LINE_GAP), self.fg, self.scale, self.bg)


class Button(Widget):
    """A tappable rectangle. `action` is what a tap does (a menu option)."""

    def __init__(self, key, x, y, w, h, action):
        super().__init__(key, x, y, w, h)
        self.action = action
        self.label, self.color = theme.BUTTONS[action]

    def sig(self):
        return ("button", self.bounds(), self.action)

    def center(self):
        return (self.x + self.w // 2, self.y + self.h // 2)

    def contains(self, px, py, margin=0):
        return (self.x - margin <= px < self.x + self.w + margin
                and self.y - margin <= py < self.y + self.h + margin)

    def draw(self, canvas):
        canvas.fill_rect(self.x, self.y, self.w, self.h, self.color)
        scale = 2 if len(self.label) * FONT_PX * 2 <= self.w - 12 else 1
        char = FONT_PX * scale
        tx = self.x + (self.w - len(self.label) * char) // 2
        ty = self.y + (self.h - char) // 2
        canvas.text(self.label, tx, ty, theme.TEXT, scale, self.color)


class ProgressBar(Widget):
    def __init__(self, key, x, y, w, h, fraction, fg=theme.BLUE, bg=theme.BAR_BG):
        super().__init__(key, x, y, w, h)
        self.fraction = max(0.0, min(1.0, fraction))
        self.fg = fg
        self.bg = bg

    def sig(self):
        # Only redraw when the bar moves by a whole pixel.
        return ("bar", self.bounds(), int(self.fraction * self.w), self.fg)

    def draw(self, canvas):
        filled = int(self.fraction * self.w)
        canvas.fill_rect(self.x, self.y, self.w, self.h, self.bg)
        if filled:
            canvas.fill_rect(self.x, self.y, filled, self.h, self.fg)


class Cross(Widget):
    """A calibration target centered on (cx, cy)."""

    def __init__(self, key, cx, cy, color=theme.TEXT, bg=theme.BG, size=40):
        super().__init__(key, cx - size // 2, cy - size // 2, size, size)
        self.cx, self.cy, self.color, self.bg = cx, cy, color, bg

    def sig(self):
        return ("cross", self.bounds(), self.color)

    def draw(self, canvas):
        canvas.fill_rect(self.x, self.y, self.w, self.h, self.bg)
        canvas.fill_rect(self.x, self.cy - 1, self.w, 3, self.color)
        canvas.fill_rect(self.cx - 1, self.y, 3, self.h, self.color)


class Screen:
    def __init__(self, name, widgets, bg=theme.BG):
        self.name = name
        self.widgets = widgets
        self.bg = bg

    def buttons(self):
        return [w for w in self.widgets if isinstance(w, Button)]
