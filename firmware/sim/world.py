"""
sim/world.py - a small physical model of the fixture and the ProMag.

The simulated drivers read from and write to this one object, so the
whole control program can run with no hardware attached. It models:

  * the relay box and E-stop (motor + solenoid power),
  * the ClearPath: homing on enable, moves selected by A/B, HLFB,
    shutdown faults cleared by toggling Enable,
  * the ProMag: safety, hub 1 / hub 2 latching on each cock,
    firing, and the bang,
  * the operator: Go / Stop / E-stop, selectors, touch taps,
    driven by a timed scenario.

FAULT INJECTION
Pass faults={"fault_name": attempt_number}. The attempt number counts every
time the safety-on solenoid fires (the start of each cycle attempt,
including a restart after a pause), starting at 1. Each injected fault
happens once. Names are in FAULT_NAMES.

SCENARIOS
Pass a list of (seconds_from_now, action, value). Actions:
  "go"        press and release Go (value ignored)
  "stop"      True = Stop pressed, False = released
  "estop"     True = E-stop pressed, False = released
  "selector"  "left" / "center" / "right"
  "fire_side" "front" / "back"
  "tap"       (x, y) or a button name the UI has registered
  "wifi"      True / False: WiFi up or down
  "ntfy_up"   True / False: the ntfy server reachable or not
  "choose"    a menu option ("retract", "resume", ...). Stand-in for the
              touchscreen until step 4. Choices queue up and are applied
              in order, each as soon as the menu offers it.
"""

from util import timebase

FAULT_NAMES = (
    "hub1_no_latch",     # first cock does not latch hub 1: beam 1 never breaks
    "hub1_drops_early",  # hub 1 latches, then slips out after SIM_HUB_DROP_S
    "hub2_no_latch",
    "hub2_drops_early",
    "no_fire",           # main solenoid fires but nothing releases
    "partial_fire",      # only hub 1 fires: beam 2 stays broken
    "no_bang",           # both hubs fire but the mic hears nothing
    "phantom_bang",      # mic hears a bang but neither hub moves
    "motor_fault",       # the ClearPath shuts down on its next move
)

GO_PRESS_MS = 100


class SimWorld:
    def __init__(self, cfg, faults=None, verbose=False):
        faults = dict(faults or {})
        for name in faults:
            if name not in FAULT_NAMES:
                raise ValueError("Unknown sim fault: " + str(name))
        self.cfg = cfg
        self.faults = faults
        self.faults_triggered = []
        self.verbose = verbose

        # Operator controls
        self.go_held_until = -1
        self.stop_pressed = False
        self.estop_pressed = False
        self.selector = "center"
        self.fire_side = "front"
        self.touch_queue = []
        self.choice_queue = []

        # Power
        self.relay_on = False

        # Network
        self.wifi_up = True
        self.ntfy_up = True
        self.sent_alerts = []
        self.post_attempts = 0

        # ClearPath pins (written by the sim motor driver)
        self.enable_pin = False
        self.ab = (0, 0)

        # ClearPath internal state
        self.motor_active = False
        self.homed = False
        self.motor_faulted = False
        self.busy = None            # None, "homing" or "move"
        self.busy_until = 0
        self.pending_position = None
        self.arm_position = cfg.POS_REST
        self._ab_applied = (0, 0)
        self._ab_to_pos = {}
        for pos, ab in cfg.POSITION_INPUTS.items():
            self._ab_to_pos[tuple(ab)] = pos

        # ProMag state
        self.safety_on = False
        self.hub1 = False
        self.hub2 = False
        self.attempt = 0
        self.bang_until = -1
        self.shots_fired = 0

        # Solenoid outputs as last written
        self.solenoid = {}

        self._timed = []        # (due_ms, function, argument)
        self._scenario = []     # (due_ms, order, action, value)
        self._scenario_seq = 0

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def powered(self):
        """Motor and solenoid power: relay requested AND E-stop not pressed."""
        return self.relay_on and not self.estop_pressed

    def log(self, msg):
        if self.verbose:
            print("[sim {:8.2f}s] {}".format(timebase.now_ms() / 1000, msg))

    def _fault_now(self, name):
        """True once, on the attempt the fault was scheduled for."""
        if name in self.faults_triggered or self.faults.get(name) != self.attempt:
            return False
        self.faults_triggered.append(name)
        return True

    def _after(self, delay_ms, fn, arg=None):
        self._timed.append((timebase.now_ms() + delay_ms, fn, arg))

    # ------------------------------------------------------------------
    # Scenario
    # ------------------------------------------------------------------
    def load_scenario(self, events):
        """Events at the same time keep the order they were written in
        (MicroPython's sort is not stable, so the position is part of the key)."""
        now = timebase.now_ms()
        for t_s, action, value in events:
            self._scenario_seq += 1
            self._scenario.append((now + timebase.ms(t_s), self._scenario_seq, action, value))
        self._scenario.sort(key=lambda e: (e[0], e[1]))

    def scenario_done(self):
        return len(self._scenario) == 0

    def _run_scenario(self, now):
        while self._scenario and self._scenario[0][0] <= now:
            _, _, action, value = self._scenario.pop(0)
            self.log("operator: {} {}".format(action, value))
            if action == "go":
                self.go_held_until = now + GO_PRESS_MS
            elif action == "stop":
                self.stop_pressed = bool(value)
            elif action == "estop":
                self.estop_pressed = bool(value)
            elif action == "selector":
                self.selector = value
            elif action == "fire_side":
                self.fire_side = value
            elif action == "tap":
                self.touch_queue.append(value)
            elif action == "wifi":
                self.wifi_up = bool(value)
            elif action == "ntfy_up":
                self.ntfy_up = bool(value)
            elif action == "choose":
                self.choice_queue.append(value)
            else:
                raise ValueError("Unknown scenario action: " + str(action))

    # ------------------------------------------------------------------
    # Main update: call before every read (the sim drivers do this)
    # ------------------------------------------------------------------
    def update(self):
        now = timebase.now_ms()
        self._run_scenario(now)
        self._run_timed(now)
        self._update_motor(now)

    def _run_timed(self, now):
        due = [e for e in self._timed if e[0] <= now]
        if not due:
            return
        self._timed = [e for e in self._timed if e[0] > now]
        for _, fn, arg in due:
            fn(arg)

    # ------------------------------------------------------------------
    # ClearPath model
    # ------------------------------------------------------------------
    def _update_motor(self, now):
        if not self.powered() and self.motor_active:
            self.log("motor: lost power, home reference lost")
            self.motor_active = False
            self.homed = False
            self.motor_faulted = False
            self.busy = None

        enabled = self.powered() and self.enable_pin

        if enabled and not self.motor_active:
            self.motor_active = True
            if self.motor_faulted:
                self.log("motor: fault cleared by Enable toggle")
                self.motor_faulted = False
            if self.cfg.HOME_ON_EVERY_ENABLE or not self.homed:
                self.log("motor: homing")
                self.homed = False
                self.busy = "homing"
                self.busy_until = now + timebase.ms(self.cfg.SIM_HOMING_S)
        elif not enabled and self.motor_active:
            self.log("motor: disabled")
            self.motor_active = False
            self.busy = None

        if self.busy is not None and now >= self.busy_until:
            if self.busy == "homing":
                self.homed = True
                self.arm_position = self.cfg.POS_REST
                self._ab_applied = tuple(self.cfg.POSITION_INPUTS[self.cfg.POS_REST])
                self.log("motor: homed, parked at rest")
            else:
                self.arm_position = self.pending_position
                self.log("motor: arrived at position {}".format(self.arm_position))
                self._on_arrival(self.arm_position)
            self.busy = None

        if (self.motor_active and self.homed and not self.motor_faulted
                and self.busy is None and tuple(self.ab) != self._ab_applied):
            self._ab_applied = tuple(self.ab)
            target = self._ab_to_pos[self._ab_applied]
            if self._fault_now("motor_fault"):
                self.log("motor: SHUTDOWN (injected fault)")
                self.motor_faulted = True
                return
            self.busy = "move"
            self.pending_position = target
            self.busy_until = now + timebase.ms(self.cfg.SIM_MOVE_S)

    def hlfb_asserted(self):
        """HLFB conducting: enabled, homed, not moving, no fault."""
        return (self.powered() and self.motor_active and self.homed
                and not self.motor_faulted and self.busy is None)

    # ------------------------------------------------------------------
    # ProMag model
    # ------------------------------------------------------------------
    def _on_arrival(self, position):
        drop_ms = timebase.ms(self.cfg.SIM_HUB_DROP_S)
        if position == self.cfg.POS_COCK_1:
            if self._fault_now("hub1_no_latch"):
                self.log("promag: hub 1 did NOT latch (injected)")
                return
            self.hub1 = True
            self.log("promag: hub 1 latched")
            if self._fault_now("hub1_drops_early"):
                self._after(drop_ms, self._unlatch, 1)
        elif position == self.cfg.POS_COCK_2:
            if self._fault_now("hub2_no_latch"):
                self.log("promag: hub 2 did NOT latch (injected)")
                return
            self.hub2 = True
            self.log("promag: hub 2 latched")
            if self._fault_now("hub2_drops_early"):
                self._after(drop_ms, self._unlatch, 2)

    def _unlatch(self, hub):
        self.log("promag: hub {} slipped out (injected)".format(hub))
        if hub == 1:
            self.hub1 = False
        else:
            self.hub2 = False

    def set_solenoid(self, name, energized):
        was_on = self.solenoid.get(name, False)
        self.solenoid[name] = energized
        if not energized or was_on or not self.powered():
            return
        self.log("solenoid: {} fired".format(name))
        if name == "safety_on":
            self.attempt += 1
            self.safety_on = True
        elif name == "safety_off":
            self.safety_on = False
        elif name in ("main_front", "main_back"):
            self._trigger()

    def _trigger(self):
        if self.safety_on or not (self.hub1 or self.hub2):
            self.log("promag: trigger pressed, nothing to fire")
            return
        if self._fault_now("no_fire"):
            self.log("promag: trigger pressed, did NOT fire (injected)")
            return
        if self._fault_now("phantom_bang"):
            self.log("promag: bang heard, hubs did NOT move (injected)")
            self.bang_until = timebase.now_ms() + self.cfg.SIM_BANG_MS
            return
        if self._fault_now("partial_fire"):
            result = "partial"
        elif self._fault_now("no_bang"):
            result = "silent"
        else:
            result = "full"
        self._after(self.cfg.SIM_FIRE_DELAY_MS, self._fire_result, result)

    def _fire_result(self, result):
        self.shots_fired += 1
        self.hub1 = False
        if result != "partial":
            self.hub2 = False
        if result != "silent":
            self.bang_until = timebase.now_ms() + self.cfg.SIM_BANG_MS
        self.log("promag: fired ({})".format(result))

    def bang_active(self):
        return timebase.now_ms() < self.bang_until
