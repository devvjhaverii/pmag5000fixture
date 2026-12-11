"""
util/touchcal.py - three-point touch calibration.

Resistive touch reports raw numbers, not pixels, and the axes may be
swapped or flipped depending on how the screen is mounted. Tapping three
known points gives an exact mapping (an affine transform) that handles
all of that:
    x = a*rx + b*ry + c
    y = d*rx + e*ry + f
"""

import json

# Where the calibration crosses are drawn (screen pixels, 480 x 320).
POINTS = ((48, 80), (432, 160), (240, 272))


def compute(raw_points, screen_points=POINTS):
    """raw_points: three (rx, ry) taps on the three crosses.
    Returns (a, b, c, d, e, f). Raises ValueError if the taps are unusable
    (e.g. all in a line, or the same spot tapped twice)."""
    (x1, y1), (x2, y2), (x3, y3) = raw_points
    det = x1 * (y2 - y3) - y1 * (x2 - x3) + (x2 * y3 - x3 * y2)
    if abs(det) < 1e-6:
        raise ValueError("Calibration taps are in a line; try again")
    coeffs = []
    for axis in (0, 1):
        s1, s2, s3 = (p[axis] for p in screen_points)
        a = (s1 * (y2 - y3) - y1 * (s2 - s3) + (s2 * y3 - s3 * y2)) / det
        b = (x1 * (s2 - s3) - s1 * (x2 - x3) + (x2 * s3 - x3 * s2)) / det
        c = (x1 * (y2 * s3 - y3 * s2) - y1 * (x2 * s3 - x3 * s2) + s1 * (x2 * y3 - x3 * y2)) / det
        coeffs.extend((a, b, c))
    return tuple(coeffs)


def apply(cal, raw):
    a, b, c, d, e, f = cal
    rx, ry = raw
    return (int(round(a * rx + b * ry + c)), int(round(d * rx + e * ry + f)))


def save(path, cal):
    with open(path, "w") as fh:
        fh.write(json.dumps(list(cal)))


def load(path):
    try:
        with open(path) as fh:
            cal = json.loads(fh.read())
        return tuple(cal) if len(cal) == 6 else None
    except (OSError, ValueError):
        return None
