"""
ui/app.py - runs the touchscreen.

Every loop pass: read a tap and act on it. Every UI_REFRESH_MS (or at once
after a change): build the screen for the current state and redraw only
the widgets that changed.

UI-only features (the core knows nothing about them):
  * Abort asks "Abort this run?" before ending a run.
  * Touch calibration (3 crosses), forced at boot if none is saved.
  * Run time and estimated time left, from the core's events.
"""

from core import state_machine as sm
from ui import screens, theme
from util import timebase, touchcal

CAL_ALLOWED_STATES = (sm.NEEDS_HOME, sm.SETUP)


class UI:
    def __init__(self, hw, fixture, cfg):
        self.hw = hw
        self.fixture = fixture
        self.cfg = cfg
        self.display = hw.display
        self.touch = hw.touch
        self.modal = None            # None or "abort_confirm"
        self.cal_step = None         # None, or 0-2 while calibrating
        self.cal_message = ""
        self.wifi = None             # set by step 5 (True/False); None hides it
        self.last_run = ""
        self._cal_raw = []
        self._run_started_ms = None
        self._run_ended_ms = None
        self._eta = None             # (time_ms when estimated, seconds left then)
        self._screen_name = None
        self._drawn = {}             # widget key -> (signature, bounds)
        self._buttons = []
        self._last_state = None
        self._last_refresh = timebase.now_ms()
        self._refresh_now = True

        fixture.add_listener(self._on_event)
        cal = touchcal.load(cfg.TOUCH_CAL_FILE)
        if cal:
            self.touch.set_calibration(cal)
        if self.touch.needs_calibration():
            self.cal_step = 0

    # ------------------------------------------------------------------
    def update(self):
        self._handle_input()
        state = self.fixture.state
        if state != self._last_state:
            self._last_state = state
            self.modal = None
            if self.cal_step is not None and state not in CAL_ALLOWED_STATES \
                    and not self.touch.needs_calibration():
                self.cal_step = None
            self._refresh_now = True
        if self._refresh_now or timebase.elapsed_ms(self._last_refresh) >= self.cfg.UI_REFRESH_MS:
            self.render()

    def render(self):
        self._draw(screens.build(self.view()))
        self._last_refresh = timebase.now_ms()
        self._refresh_now = False

    def view(self):
        v = self.fixture.status()
        now = timebase.now_ms()
        elapsed = None
        if self._run_started_ms is not None:
            end = self._run_ended_ms if self._run_ended_ms is not None else now
            elapsed = timebase.diff_ms(end, self._run_started_ms) / 1000
        eta = None
        if self._eta is not None and v["state"] == sm.RUNNING:
            at_ms, left_s = self._eta                 # counts down between cycles
            eta = max(0, left_s - timebase.diff_ms(now, at_ms) / 1000)
        v.update({
            "fixture_name": self.cfg.FIXTURE_NAME,
            "elapsed_s": elapsed,
            "eta_s": eta,
            "last_run": self.last_run,
            "estop_released": not self.hw.inputs.estop_active(),
            "modal": self.modal,
            "cal_step": self.cal_step,
            "wifi": self.wifi,
        })
        if self.cal_step is not None:
            v["message"] = self.cal_message
        return v

    # ------------------------------------------------------------------
    # Drawing: full redraw on a new screen, otherwise only what changed
    # ------------------------------------------------------------------
    def _draw(self, screen):
        if screen.name != self._screen_name:
            self.display.fill(screen.bg)
            self._screen_name = screen.name
            self._drawn = {}
        new = {}
        for w in screen.widgets:
            new[w.key] = (w.sig(), w.bounds())
        for key, (_, (x, y, w, h)) in self._drawn.items():
            if key not in new:
                self.display.fill_rect(x, y, w, h, screen.bg)     # widget gone: clear it
        for w in screen.widgets:
            old = self._drawn.get(w.key)
            if old is None or old[0] != new[w.key][0]:
                w.draw(self.display)
        self._drawn = new
        self._buttons = screen.buttons()
        if hasattr(self.touch, "register_buttons"):              # simulation only
            self.touch.register_buttons({b.action: b.center() for b in self._buttons})

    # ------------------------------------------------------------------
    # Taps
    # ------------------------------------------------------------------
    def _handle_input(self):
        if self.cal_step is not None:
            raw = self.touch.get_tap(raw=True)
            if raw:
                self._calibration_tap(raw)
            return
        tap = self.touch.get_tap()
        if tap:
            for b in self._buttons:
                if b.contains(tap[0], tap[1], theme.TAP_MARGIN):
                    self._do(b.action)
                    break

    def _do(self, action):
        if action == "cal":
            if self.fixture.state in CAL_ALLOWED_STATES:
                self.cal_step = 0
                self._cal_raw = []
                self.cal_message = ""
        elif action == "abort":
            self.modal = "abort_confirm"
        elif action == "abort_yes":
            self.modal = None
            self.fixture.choose("abort")
        elif action == "abort_no":
            self.modal = None
        else:
            self.fixture.choose(action)
        self._refresh_now = True

    def _calibration_tap(self, raw):
        self._cal_raw.append(raw)
        if len(self._cal_raw) < 3:
            self.cal_step = len(self._cal_raw)
        else:
            try:
                cal = touchcal.compute(self._cal_raw)
                self.touch.set_calibration(cal)
                touchcal.save(self.cfg.TOUCH_CAL_FILE, cal)
                self.cal_step = None
                self.cal_message = ""
            except ValueError as e:
                self.cal_step = 0
                self.cal_message = str(e)
            self._cal_raw = []
        self._refresh_now = True

    # ------------------------------------------------------------------
    def _on_event(self, event, data):
        if event == "run_started":
            self._run_started_ms = data["time_ms"]
            self._run_ended_ms = None
            self._eta = None
        elif event == "cycle_passed" and self._run_started_ms is not None:
            # Re-estimate the time left once per cycle, from the average so far.
            elapsed = timebase.diff_ms(data["time_ms"], self._run_started_ms) / 1000
            left = elapsed / data["cycle"] * (data["target"] - data["cycle"])
            self._eta = (data["time_ms"], left)
        elif event == "run_complete":
            self._run_ended_ms = data["time_ms"]
            self.last_run = "Last run: complete, {}/{}".format(data["count"], data["target"])
        elif event == "run_aborted":
            self._run_ended_ms = data["time_ms"]
            self.last_run = "Last run: aborted at {}/{}".format(data["count"], data["target"])
        self._refresh_now = True
