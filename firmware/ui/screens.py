"""
ui/screens.py - what each screen shows.

build(view) turns a "view" (fixture.status() plus a few UI extras) into a
Screen: a list of widgets. These are plain functions with no drawing
code, so changing a layout means editing one function here.

View keys used: state, count, target, fire_side, run_active, step,
step_name, fault, fault_text, options, busy, message, fixture_name,
elapsed_s, eta_s, last_run, estop_released, modal, cal_step, wifi.
"""

from core import faults
from ui import theme
from ui.widgets import Box, Button, Cross, Label, ProgressBar, Screen
from util import touchcal

M = theme.MARGIN
BODY_W = theme.W - 2 * M


def build(v):
    if v.get("cal_step") is not None:
        return _calibration(v)
    if v.get("modal") == "abort_confirm":
        return _abort_confirm(v)
    return _BUILDERS[v["state"]](v)


# ----------------------------------------------------------------------
# Shared pieces
# ----------------------------------------------------------------------
def _header(v, color=theme.HEADER, right=None):
    right = right if right is not None else theme.STATE_WORDS.get(v["state"], "")
    wifi = v.get("wifi")
    name = v.get("fixture_name", "FIXTURE").upper()
    widgets = [
        Box("hdr", 0, 0, theme.W, theme.HEADER_H, color),
        Label("hdr_name", 10, 10, 230, 16, name, 2, bg=color),
        Label("hdr_state", 260, 10, 210, 16, right, 2, bg=color, align="right"),
    ]
    if wifi is not None:
        # Small dot after the name: green = WiFi connected, amber = no WiFi.
        widgets.append(Box("hdr_wifi", 244, 13, 10, 10, theme.GREEN if wifi else theme.AMBER))
    return widgets


def _footer(text, color=theme.MUTED):
    return Label("footer", 10, theme.FOOTER_Y, theme.W - 20, 40, text, 2,
                 fg=color, wrap=True)


def _buttons(actions, y=theme.BUTTON_Y):
    """Up to three buttons in a row, spread across the width."""
    if not actions:
        return []
    n = len(actions)
    w = (BODY_W - (n - 1) * theme.BUTTON_GAP) // n
    if n == 1:
        w = 200
        return [Button("btn0", (theme.W - w) // 2, y, w, theme.BUTTON_H, actions[0])]
    return [Button("btn{}".format(i), M + i * (w + theme.BUTTON_GAP), y, w,
                   theme.BUTTON_H, a) for i, a in enumerate(actions)]


def _count_text(v):
    return "{} / {}".format(v["count"], v["target"])


def _hms(seconds):
    if seconds is None:
        return "--:--:--"
    s = int(seconds)
    return "{}:{:02d}:{:02d}".format(s // 3600, (s // 60) % 60, s % 60)


# ----------------------------------------------------------------------
# One function per screen
# ----------------------------------------------------------------------
def _needs_home(v):
    return Screen("needs_home", _header(v) + [
        Label("title", M, 60, BODY_W, 24, "Clear the fixture", 3),
        Label("body", M, 100, BODY_W, 60,
              "Keep hands and the device away from the arm, then press GO to home it.",
              2, wrap=True),
        Button("cal", 370, 196, 90, 48, "cal"),
        _footer(v["message"] or "Tap CAL to calibrate the touchscreen"),
    ])


def _homing(v):
    return Screen("homing", _header(v) + [
        Label("title", M, 60, BODY_W, 24, "Homing...", 3),
        Label("body", M, 100, BODY_W, 40, "Keep clear of the arm.", 2, wrap=True),
        _footer("Press STOP to cancel"),
    ])


def _home_failed(v):
    return Screen("home_failed", _header(v, theme.RED) + [
        Label("title", M, 56, BODY_W, 24, "HOMING FAILED", 3, fg=theme.RED),
        Label("fault", M, 92, BODY_W, 60, v["fault_text"], 2, wrap=True),
    ] + _buttons(v["options"]) + [
        _footer(v["message"] or "Check the arm and the hard stop, then tap RETRY"),
    ])


def _setup(v):
    target = v["target"]
    target_text = str(target) if target is not None else "ERR"
    widgets = _header(v) + [
        Label("lbl_cycles", M, 52, 200, 16, "CYCLES", 2, fg=theme.MUTED),
        Label("cycles", M, 76, 220, 48, target_text, 6),
        Label("lbl_side", 260, 52, 200, 16, "FIRE SIDE", 2, fg=theme.MUTED),
        Label("side", 260, 84, 200, 32, v["fire_side"].upper(), 4),
        Label("body", M, 148, BODY_W, 16, "Load device, then press GO", 2),
        Label("last_run", M, 180, 340, 40, v.get("last_run") or "", 2,
              fg=theme.MUTED, wrap=True),
        Button("cal", 370, 196, 90, 48, "cal"),
    ]
    if v["message"]:
        widgets.append(_footer(v["message"], theme.AMBER))
    else:
        widgets.append(_footer("Set CYCLES and FIRE SIDE with the switches"))
    return Screen("setup", widgets)


def _running(v):
    target = v["target"] or 1
    eta = v.get("eta_s")
    return Screen("running", _header(v, theme.BLUE) + [
        Label("lbl_count", M, 50, 200, 16, "COUNT", 2, fg=theme.MUTED),
        Label("count", M, 72, BODY_W, 40, _count_text(v), 5),
        ProgressBar("bar", M, 122, BODY_W, 20, v["count"] / target),
        Label("step", M, 156, BODY_W, 16,
              "Step {}/11  {}".format(v["step"], v["step_name"]) if v["step"] else "", 2),
        Label("side", M, 186, 210, 16, "Fire: " + v["fire_side"].upper(), 2),
        Label("time", 240, 186, 220, 16, "Time " + _hms(v.get("elapsed_s")), 2, align="right"),
        Label("eta", 240, 212, 220, 16, ("Left " + _hms(eta)) if eta is not None else "",
              2, fg=theme.MUTED, align="right"),
        _footer(v["message"] or "Press STOP to pause"),
    ])


def _paused(v):
    kind = faults.kind(v["fault"]) if v["fault"] else "stop"
    if kind == "stop":
        color, title = theme.AMBER, "STOPPED"
    elif kind == "motor":
        color, title = theme.RED, "MOTOR FAULT"
    elif kind == "resume":
        color, title = theme.BLUE, "PAUSED"
    else:
        color, title = theme.RED, "FAULT"
    widgets = _header(v, color) + [
        Label("title", M, 50, BODY_W, 24, title, 3, fg=color),
        Label("fault", M, 82, BODY_W, 56, v["fault_text"], 2, wrap=True),
        Label("cycle", M, 146, BODY_W, 16,
              "At cycle {} of {}".format(v["count"] + 1, v["target"]), 2, fg=theme.MUTED),
    ]
    if v["busy"]:
        widgets.append(Label("busy", M, 212, BODY_W, 16,
                             (v["message"] or "Working") + "...", 2, align="center"))
    else:
        widgets += _buttons(v["options"])
    footer = "Please wait" if v["busy"] else (v["message"] or "Choose what to do next")
    widgets.append(_footer(footer))
    return Screen("paused:" + kind, widgets)


def _estop(v):
    widgets = _header(v, theme.RED) + [
        Label("title", 0, 56, theme.W, 48, "E-STOP", 6, fg=theme.RED, align="center"),
        Label("body", 0, 120, theme.W, 16, "Motor + solenoid power OFF", 2, align="center"),
        Label("count", 0, 148, theme.W, 16,
              ("Count kept: " + _count_text(v)) if v["run_active"] else "", 2,
              fg=theme.MUTED, align="center"),
    ]
    if v.get("estop_released"):
        widgets += _buttons(["confirm"])
        widgets.append(_footer("Tap CONFIRM to power up and re-home the arm"))
    else:
        widgets.append(_footer("Release the E-stop to continue", theme.AMBER))
    return Screen("estop", widgets)


def _complete(v):
    return Screen("complete", _header(v, theme.GREEN) + [
        Label("title", 0, 52, theme.W, 24, "RUN COMPLETE", 3, fg=theme.GREEN, align="center"),
        Label("count", 0, 88, theme.W, 40, _count_text(v), 5,
              align="center"),
        Label("time", 0, 150, theme.W, 16, "Time " + _hms(v.get("elapsed_s")), 2,
              fg=theme.MUTED, align="center"),
    ] + _buttons(v["options"]) + [
        _footer("Tap DONE to set up the next run"),
    ])


def _abort_confirm(v):
    return Screen("abort_confirm", _header(v, theme.RED, "ABORT?") + [
        Label("title", M, 56, BODY_W, 24, "Abort this run?", 3),
        Label("body", M, 96, BODY_W, 16, "Counted so far: " + _count_text(v), 2),
        Label("warn", M, 124, BODY_W, 40, "The run ends and cannot be resumed.", 2,
              fg=theme.MUTED, wrap=True),
    ] + _buttons(["abort_yes", "abort_no"]) + [
        _footer(""),
    ])


def _calibration(v):
    step = v["cal_step"]
    cx, cy = touchcal.POINTS[step]
    return Screen("calibrate", _header(v, theme.HEADER, "TOUCH SETUP") + [
        Cross("cross", cx, cy),
        Label("body", 90, 100, 300, 40,
              "Tap the center of the cross ({}/3)".format(step + 1), 2, wrap=True),
        _footer(v.get("message") or "Use the stylus"),
    ])


_BUILDERS = {
    "needs_home": _needs_home,
    "homing": _homing,
    "home_failed": _home_failed,
    "setup": _setup,
    "running": _running,
    "paused": _paused,
    "estop": _estop,
    "complete": _complete,
}
