"""
tests/test_ui.py - checks the touchscreen: every screen fits, only
changed parts are redrawn, and taps drive the fixture correctly.

Laptop:  python3 -m tests.test_ui
Pico:    import tests.test_ui as t; t.run_all()
"""

import os

import config
import main
from tests import fsutil
from core import state_machine as sm
from drivers.display import FONT_PX
from ui import screens, theme
from ui.app import UI
from ui.samples import SAMPLES
from ui.widgets import Box, Button, Label, LINE_GAP, wrap
from util import timebase, touchcal

COUNT_PATH = "test_ui_count.json"
CAL_PATH = "test_touch_cal.json"
_app = None


# ---------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------
def clean():
    fsutil.remove_tree("test_ui_logs")
    for p in (COUNT_PATH, COUNT_PATH + ".tmp", CAL_PATH):
        try:
            os.remove(p)
        except OSError:
            pass


def build(faults=None, events=None, selector="left"):
    global _app
    clean()
    config.TOUCH_CAL_FILE = CAL_PATH
    scenario = [(0.0, "selector", selector)] + (events or [])
    _app = main.App(faults=faults, scenario=scenario, counter_path=COUNT_PATH, log_dir="test_ui_logs")
    log = []
    _app.fixture.add_listener(lambda e, d: log.append(e))
    return _app, log


def run_until(condition, max_s):
    end = timebase.now_ms() + timebase.ms(max_s)
    while timebase.now_ms() < end:
        _app.tick()
        if condition():
            return True
        timebase.sleep_ms(config.LOOP_PERIOD_MS)
    return False


def tap(*names_or_points):
    for t in names_or_points:
        _app.hw.world.touch_queue.append(t)


def on_screen(text):
    return any(text in t for t in _app.hw.display.texts())


def start_run(app):
    app.hw.world.load_scenario([(1.0, "go", None), (7.0, "go", None)])
    assert run_until(lambda: app.fixture.state == sm.RUNNING, 20)


def _overlaps(a, b):
    ax, ay, aw, ah = a.bounds()
    bx, by, bw, bh = b.bounds()
    return ax < bx + bw and bx < ax + aw and ay < by + bh and by < ay + ah


def _contains(outer, inner):
    ox, oy, ow, oh = outer.bounds()
    ix, iy, iw, ih = inner.bounds()
    return ox <= ix and oy <= iy and ix + iw <= ox + ow and iy + ih <= oy + oh


# ---------------------------------------------------------------------
# Layout tests (every sample screen)
# ---------------------------------------------------------------------
def test_every_screen_fits():
    for title, view in SAMPLES:
        screen = screens.build(view)
        for w in screen.widgets:
            x, y, ww, hh = w.bounds()
            assert x >= 0 and y >= 0 and x + ww <= theme.W and y + hh <= theme.H, \
                "{}: {} off screen".format(title, w.key)
            if isinstance(w, Label):
                char = FONT_PX * w.scale
                if w.wrap:
                    needed = wrap(w.text, ww // char)
                    fits = len(needed) <= (hh + LINE_GAP) // (char + LINE_GAP)
                else:
                    fits = len(w.text) * char <= ww
                assert fits, "{}: text cut off in '{}': {}".format(title, w.key, w.text)
            if isinstance(w, Button):
                assert len(w.label) * FONT_PX <= ww, "{}: button label too long".format(title)


def test_no_widgets_overlap():
    for title, view in SAMPLES:
        ws = screens.build(view).widgets
        for i in range(len(ws)):
            for j in range(i + 1, len(ws)):
                a, b = ws[i], ws[j]
                if not _overlaps(a, b):
                    continue
                inside_box = (isinstance(a, Box) and _contains(a, b)) or \
                             (isinstance(b, Box) and _contains(b, a))
                assert inside_box, "{}: '{}' overlaps '{}'".format(title, a.key, b.key)


def test_buttons_are_big_enough_for_a_stylus():
    for title, view in SAMPLES:
        for b in screens.build(view).buttons():
            assert b.w >= 80 and b.h >= 48, "{}: button '{}' too small".format(title, b.action)


# ---------------------------------------------------------------------
# Behaviour tests (full program in simulation)
# ---------------------------------------------------------------------
def test_only_changed_parts_redraw_while_running():
    app, log = build(selector="center")
    start_run(app)
    assert run_until(lambda: app.fixture.counter.count == 2, 60)
    full_before = app.hw.display.full_redraws
    ops_before = app.hw.display.op_count
    assert run_until(lambda: app.fixture.counter.count == 4, 60)
    ops_per_cycle = (app.hw.display.op_count - ops_before) / 2
    assert app.hw.display.full_redraws == full_before, "no full redraw mid-run"
    assert ops_per_cycle < 120, "too much redrawing: {} ops per cycle".format(ops_per_cycle)
    assert on_screen("4 / 100")
    assert len(app.hw.display.frame) < 150, "sim screen memory must stay bounded"


def test_tap_through_a_fault_to_completion():
    app, log = build(faults={"hub1_no_latch": 1})
    tap("retract", "resume")
    start_run(app)
    assert run_until(lambda: app.fixture.state == sm.COMPLETE, 120)
    assert on_screen("RUN COMPLETE") and on_screen("1 / 1")
    tap("done")
    assert run_until(lambda: app.fixture.state == sm.SETUP, 5)
    assert on_screen("Last run: complete")


def test_abort_needs_confirmation():
    app, log = build(faults={"no_fire": 1}, selector="center")
    start_run(app)
    assert run_until(lambda: app.fixture.state == sm.PAUSED, 60)
    tap("retract")
    assert run_until(lambda: "abort" in app.fixture.options, 10)
    tap("abort")
    assert run_until(lambda: on_screen("Abort this run?"), 2)
    assert app.fixture.state == sm.PAUSED, "nothing aborted yet"
    tap("abort_no")
    assert run_until(lambda: not on_screen("Abort this run?"), 2)
    tap("abort", "abort_yes")
    assert run_until(lambda: app.fixture.state == sm.SETUP, 5)
    assert "run_aborted" in log


def test_estop_confirm_button_only_after_release():
    app, log = build(events=[(12.0, "estop", True), (16.0, "estop", False)])
    start_run(app)
    assert run_until(lambda: app.fixture.state == sm.ESTOP, 20)
    run_until(lambda: False, 0.5)
    assert on_screen("E-STOP") and not on_screen("CONFIRM")
    assert run_until(lambda: on_screen("CONFIRM"), 10)
    tap("confirm", "resume")
    assert run_until(lambda: app.fixture.state == sm.COMPLETE, 60)


def test_taps_outside_buttons_do_nothing():
    app, log = build(faults={"no_bang": 1})
    start_run(app)
    assert run_until(lambda: app.fixture.state == sm.PAUSED, 60)
    options = list(app.fixture.options)
    tap((5, 300), (470, 40), (240, 150))
    run_until(lambda: False, 1)
    assert app.fixture.state == sm.PAUSED and app.fixture.options == options


def test_running_screen_shows_progress():
    app, log = build(selector="center")
    start_run(app)
    assert run_until(lambda: app.fixture.counter.count == 1, 60)
    run_until(lambda: False, 0.5)
    assert on_screen("1 / 100") and on_screen("Fire: FRONT")
    assert any(t.startswith("Left ") for t in app.hw.display.texts()), "time-left estimate shown"


def test_touch_calibration_math_handles_swapped_axes():
    def raw_of(p):                       # a screen mounted rotated + flipped
        x, y = p
        return (3900 - 11 * y, 180 + 7.5 * x)
    cal = touchcal.compute([raw_of(p) for p in touchcal.POINTS])
    for p in ((0, 0), (479, 319), (123, 45), (300, 250)):
        got = touchcal.apply(cal, raw_of(p))
        assert abs(got[0] - p[0]) <= 1 and abs(got[1] - p[1]) <= 1, (p, got)


def test_calibration_rejects_taps_in_a_line():
    try:
        touchcal.compute([(10, 10), (20, 20), (30, 30)])
        assert False, "should have refused"
    except ValueError:
        pass


def test_calibration_flow_from_setup():
    app, log = build(events=[(1.0, "go", None)])
    assert run_until(lambda: app.fixture.state == sm.SETUP, 20)
    tap("cal")
    assert run_until(lambda: app.ui.cal_step == 0, 2)
    assert on_screen("(1/3)")
    tap(*touchcal.POINTS)
    assert run_until(lambda: app.ui.cal_step is None, 2)
    assert touchcal.load(CAL_PATH) is not None, "calibration saved"
    assert on_screen("Load device"), "back on the setup screen"


def test_calibration_forced_when_none_saved():
    app, log = build()
    app.hw.touch._requires_calibration = True     # as on the real screen
    ui = UI(app.hw, app.fixture, config)
    assert ui.cal_step == 0


# ---------------------------------------------------------------------
# Runner
# ---------------------------------------------------------------------
TESTS = [
    test_every_screen_fits,
    test_no_widgets_overlap,
    test_buttons_are_big_enough_for_a_stylus,
    test_only_changed_parts_redraw_while_running,
    test_tap_through_a_fault_to_completion,
    test_abort_needs_confirmation,
    test_estop_confirm_button_only_after_release,
    test_taps_outside_buttons_do_nothing,
    test_running_screen_shows_progress,
    test_touch_calibration_math_handles_swapped_axes,
    test_calibration_rejects_taps_in_a_line,
    test_calibration_flow_from_setup,
    test_calibration_forced_when_none_saved,
]


def run_all():
    saved_cal_file = config.TOUCH_CAL_FILE
    passed = 0
    try:
        for test in TESTS:
            try:
                test()
                print("PASS  " + test.__name__)
                passed += 1
            except AssertionError as e:
                print("FAIL  {}: {}".format(test.__name__, e))
    finally:
        config.TOUCH_CAL_FILE = saved_cal_file
        clean()
    print("\n{}/{} passed".format(passed, len(TESTS)))
    return passed == len(TESTS)


if __name__ == "__main__":
    run_all()
