"""
ui/theme.py - colors, button labels and fixed layout numbers.
Change the look of every screen here.
"""

# Colors (r, g, b)
BG = (16, 20, 28)
TEXT = (235, 238, 245)
MUTED = (150, 158, 175)
HEADER = (38, 46, 62)
BLUE = (40, 112, 210)
GREEN = (30, 150, 80)
AMBER = (205, 135, 20)
RED = (195, 45, 45)
GREY = (85, 92, 108)
BAR_BG = (48, 56, 74)

# Screen
W = 480
H = 320
MARGIN = 20
HEADER_H = 36
FOOTER_Y = 274

# Buttons
BUTTON_H = 64
BUTTON_GAP = 16
BUTTON_Y = 192
TAP_MARGIN = 8          # taps this close to a button still count

# What each menu option is called on its button, and its color
BUTTONS = {
    "hold": ("HOLD", AMBER),
    "retract": ("RETRACT", BLUE),
    "disable": ("DISABLE", GREY),
    "resume": ("RESUME", GREEN),
    "abort": ("ABORT", RED),
    "confirm": ("CONFIRM", GREEN),
    "retry": ("RETRY", BLUE),
    "done": ("DONE", GREEN),
    "abort_yes": ("YES, ABORT", RED),
    "abort_no": ("NO", BLUE),
    "cal": ("CAL", GREY),
}

# Words in the header for each fixture state
STATE_WORDS = {
    "needs_home": "READY TO HOME",
    "homing": "HOMING",
    "home_failed": "HOME FAILED",
    "setup": "SETUP",
    "running": "RUNNING",
    "paused": "PAUSED",
    "estop": "E-STOP",
    "complete": "COMPLETE",
}
