"""
tools/preview_screens.py - draw every screen into one HTML page.

    python3 -m tools.preview_screens        # writes ui_preview.html

Open ui_preview.html in any browser. Layout, sizes and colors match the
real 480 x 320 screen; letter shapes are approximate.
"""

from tools.svg_canvas import SvgCanvas
from ui import screens
from ui.samples import SAMPLES


def render_all():
    cards = []
    for title, view in SAMPLES:
        canvas = SvgCanvas()
        screen = screens.build(view)
        canvas.fill(screen.bg)
        for w in screen.widgets:
            w.draw(canvas)
        cards.append('<figure><figcaption>{}</figcaption>{}</figure>'.format(title, canvas.svg()))
    return ("<!doctype html><meta charset='utf-8'><title>ProMag fixture screens</title>"
            "<style>body{font-family:sans-serif;background:#ddd;margin:16px}"
            "figure{display:inline-block;margin:8px}figcaption{font-weight:bold;margin:4px 0}"
            "svg{border:2px solid #333}</style><h1>ProMag fixture screens (480 x 320)</h1>"
            + "".join(cards))


if __name__ == "__main__":
    with open("ui_preview.html", "w") as f:
        f.write(render_all())
    print("Wrote ui_preview.html")
