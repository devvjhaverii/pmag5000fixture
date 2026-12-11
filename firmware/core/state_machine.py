"""
core/state_machine.py - the fixture's states and every rule for moving
between them. Matches "Operator flow" and "Fault handling" in the spec.

    NEEDS_HOME --Go--> HOMING --> SETUP --Go--> RUNNING --target--> COMPLETE
                         |                       |   ^
                         v                fault/Stop  Resume
                    HOME_FAILED                  v   |
                                               PAUSED --Abort--> SETUP
    E-stop from ANY state --> ESTOP --release+confirm--> HOMING --> PAUSED/SETUP

How it is used (see main.py):
  * call update() once per loop pass, after hardware.update();
  * the screen reads status() and offers status()["options"];
  * an operator choice is passed to choose("retract"), etc.;
  * logging and alerts subscribe with add_listener(fn); fn(event, data).

Events: run_started, cycle_passed, fault, stopped, estop, resumed,
        run_complete, run_aborted
(fault / stopped / estop carry "step": the cycle step reached, or None, so
the log can tell whether the interrupted attempt had already fired.)
"""

from util import timebase
from core import faults
from core.faults import CycleFault
from core.sequence import CycleSequence
from core.waits import wait, wait_until

NEEDS_HOME = "needs_home"
HOMING = "homing"
HOME_FAILED = "home_failed"
SETUP = "setup"
RUNNING = "running"
PAUSED = "paused"
ESTOP = "estop"
COMPLETE = "complete"


class Fixture:
    def __init__(self, hw, cfg, counter):
        self.hw = hw
        self.cfg = cfg
        self.counter = counter
        self.state = NEEDS_HOME
        self.fault = None           # current fault code, or None
        self.options = []           # menu options the operator may choose now
        self.message = ""           # one short line for the screen
        self._listeners = []
        self._seq = None            # CycleSequence while running
        self._gen = None            # its generator
        self._action = None         # generator for homing / menu actions
        self._on_action_done = None

        # Safe start: nothing powered, nothing energized.
        hw.solenoids.all_off()
        hw.motor.disable()
        hw.power.off()
        counter.load()

    # ==================================================================
    # Public API
    # ==================================================================
    def add_listener(self, fn):
        self._listeners.append(fn)

    def update(self):
        """Run one pass of the state machine."""
        go = self.hw.inputs.go_pressed()     # read every pass so stale presses never linger

        if self.hw.inputs.estop_active():
            if self.state != ESTOP:
                self._enter_estop()
            return

        if self.state == NEEDS_HOME:
            if go:
                self._start_homing(self._after_first_home)
        elif self.state == HOMING:
            if self.hw.inputs.stop_active():
                self._abandon_homing()
            else:
                self._run_action()
        elif self.state == SETUP:
            self._update_setup(go)
        elif self.state == RUNNING:
            self._update_running()
        elif self.state == PAUSED:
            self._run_action()
        elif self.state == ESTOP:
            self.message = "Released: confirm to re-home"   # only reached once released

    def choose(self, option):
        """Apply an operator menu choice. Returns False if not allowed now."""
        if option not in self.options:
            return False
        if self.state == ESTOP and self.hw.inputs.estop_active():
            return False
        if option == "resume" and self.hw.inputs.stop_active():
            self.message = "Release Stop before resuming"
            return False
        self.hw.buzzer.stop()

        if self.state == PAUSED:
            self._choose_paused(option)
        elif self.state == ESTOP and option == "confirm":
            self._start_homing(self._after_estop_home)
        elif self.state == HOME_FAILED and option == "retry":
            self.hw.motor.disable()
            self._start_homing(self._after_first_home)
        elif self.state == COMPLETE and option == "done":
            self._set_state(SETUP, options=[])
        return True

    def is_busy(self):
        """True while homing or carrying out a menu choice."""
        return self._action is not None

    def status(self):
        """Everything the screen needs, as plain values."""
        return {
            "state": self.state,
            "count": self.counter.count,
            "target": self.counter.target if self._show_run() else self.hw.inputs.cycle_target(),
            "fire_side": self.counter.fire_side if self._show_run() else self.hw.inputs.fire_side(),
            "run_active": self.counter.active,
            "step": self._seq.step if (self._seq and self.state == RUNNING) else 0,
            "step_name": self._seq.step_name() if (self._seq and self.state == RUNNING) else "",
            "fault": self.fault,
            "fault_text": faults.text(self.fault) if self.fault else "",
            "options": list(self.options),
            "busy": self._action is not None,
            "message": self.message,
        }

    def _show_run(self):
        """Show the run's own target/side (locked), not the live selectors."""
        return self.counter.active or self.state == COMPLETE

    # ==================================================================
    # Homing
    # ==================================================================
    def _start_homing(self, then):
        self._set_state(HOMING, options=[])
        self.message = "Homing"
        self._start_action(self._homing(), then)

    def _homing(self):
        self.hw.power.on()
        yield from wait(self.cfg.POWER_UP_S)
        self.hw.motor.enable()
        yield from wait_until(self.hw.motor.is_ready, self.cfg.HOMING_TIMEOUT_S, "home_timeout")

    def _abandon_homing(self):
        self._action = None
        self.hw.motor.disable()
        self._set_state(NEEDS_HOME, options=[])

    def _after_first_home(self):
        if self.counter.active:
            self._pause("power_loss", alert=False)
        else:
            self._set_state(SETUP, options=[])

    def _after_estop_home(self):
        if self.counter.active:
            self.fault = "estop"
            self._set_state(PAUSED, options=["resume", "abort"])
        else:
            self._set_state(SETUP, options=[])

    # ==================================================================
    # Setup and running
    # ==================================================================
    def _update_setup(self, go):
        if not go:
            return
        target = self.hw.inputs.cycle_target()
        if self.hw.inputs.stop_active():
            self.message = "Release Stop before starting"
        elif target is None:
            self.message = "Cycle selector wiring fault"
        elif not self.hw.motor.is_ready():
            self.message = "Motor not ready"
        else:
            side = self.hw.inputs.fire_side()
            self.counter.start(target, side)       # selectors are now locked
            self._emit("run_started", {"target": target, "fire_side": side})
            self._start_cycle()

    def _start_cycle(self):
        self.hw.buzzer.stop()                      # never sound during a cycle
        self.hw.solenoids.limit_trips = []
        self._seq = CycleSequence(self.hw, self.cfg, self.counter.fire_side)
        self._gen = self._seq.run()
        self.fault = None
        self.message = ""
        self._set_state(RUNNING, options=[])

    def _update_running(self):
        if self.hw.inputs.stop_active():
            self._pause("stopped")
            return
        try:
            next(self._gen)
        except StopIteration:
            self._cycle_passed()
        except CycleFault as e:
            self._pause(e.code)

    def _cycle_passed(self):
        self.counter.add_pass()
        self._emit("cycle_passed", {"cycle": self.counter.count, "target": self.counter.target})
        if self.counter.done():
            self._stop_sequence()
            self.counter.finish()
            self._set_state(COMPLETE, options=["done"])
            self.hw.buzzer.play("complete")
            self._emit("run_complete", {"count": self.counter.count, "target": self.counter.target})
        else:
            self._start_cycle()

    # ==================================================================
    # Pausing and the fault menu
    # ==================================================================
    def _pause(self, code, alert=True):
        step = self._seq.step if (self._seq and self.state == RUNNING) else None
        self._stop_sequence()
        self._action = None
        self.hw.solenoids.all_off()
        self.hw.mic.disarm()
        if self.counter.active:
            self.counter.save()
        self.fault = code
        self.message = ""
        self._set_state(PAUSED, options=faults.first_menu(code))
        attempt = self.counter.count + 1
        if faults.kind(code) == "stop":
            self._emit("stopped", {"cycle": attempt, "step": step})
        elif alert:
            self.hw.buzzer.play("fault")
            self._emit("fault", {"code": code, "text": faults.text(code),
                                 "cycle": attempt, "step": step})

    def _choose_paused(self, option):
        if option == "hold":
            self.message = "Holding position"
            self.options = faults.menu_after("hold")
        elif option == "retract":
            self.options = []
            if faults.kind(self.fault) == "motor" or not self.hw.motor.is_ready():
                gen = self._retract_after_motor_fault()
            else:
                gen = self._retract()
            self.message = "Retracting"
            self._start_action(gen, self._after_retract)
        elif option == "disable":
            self.hw.motor.disable()
            self.message = "Motor disabled: the lever spring may move the arm"
            self.options = faults.menu_after("disable")
        elif option == "resume":
            self.options = []
            self.message = "Resuming"
            self._start_action(self._resume_prep(), self._after_resume_prep)
        elif option == "abort":
            self._abort()

    def _retract(self):
        self.hw.motor.move_to(self.cfg.POS_REST)
        yield from wait_until(self.hw.motor.is_ready, self.cfg.MOVE_TIMEOUT_S, "motor_timeout")

    def _retract_after_motor_fault(self):
        """Clear the ClearPath fault by toggling Enable. enable() selects rest
        first, so the arm re-homes and parks at rest."""
        self.hw.motor.disable()
        yield from wait(self.cfg.ENABLE_TOGGLE_MS / 1000)
        self.hw.motor.enable()
        yield from wait_until(self.hw.motor.is_ready, self.cfg.HOMING_TIMEOUT_S, "motor_timeout")

    def _after_retract(self):
        self.message = "Arm at rest"
        self.options = faults.menu_after("retract")

    def _resume_prep(self):
        """Get the arm enabled and at rest before restarting the cycle."""
        motor = self.hw.motor
        if not motor.is_enabled():
            self.hw.power.on()
            motor.enable()
            yield from wait_until(motor.is_ready, self.cfg.HOMING_TIMEOUT_S, "motor_timeout")
        else:
            motor.move_to(self.cfg.POS_REST)
            yield from wait_until(motor.is_ready, self.cfg.MOVE_TIMEOUT_S, "motor_timeout")

    def _after_resume_prep(self):
        self._emit("resumed", {"cycle": self.counter.count + 1})
        self._start_cycle()                 # the interrupted cycle restarts from step 1

    def _abort(self):
        count, target = self.counter.count, self.counter.target
        self.counter.finish()
        self.fault = None
        self.message = ""
        if self.hw.motor.is_ready():
            self._set_state(SETUP, options=[])
        else:
            self.hw.motor.disable()
            self._set_state(NEEDS_HOME, options=[])
        self._emit("run_aborted", {"count": count, "target": target})

    # ==================================================================
    # E-stop
    # ==================================================================
    def _enter_estop(self):
        """Hardware has already cut motor + solenoid power. Make the Pico's
        outputs match, so releasing the E-stop powers nothing by itself."""
        step = self._seq.step if (self._seq and self.state == RUNNING) else None
        self._stop_sequence()
        self._action = None
        self.hw.solenoids.all_off()
        self.hw.mic.disarm()
        self.hw.motor.disable()
        self.hw.power.off()
        if self.counter.active:
            self.counter.save()
        self.fault = "estop"
        self.message = ""
        self._set_state(ESTOP, options=["confirm"])
        self.hw.buzzer.play("estop")
        data = {"cycle": self.counter.count + 1, "step": step} if self.counter.active else {}
        self._emit("estop", data)

    # ==================================================================
    # Helpers
    # ==================================================================
    def _start_action(self, gen, on_done):
        self._action = gen
        self._on_action_done = on_done

    def _run_action(self):
        if self._action is None:
            return
        try:
            next(self._action)
        except StopIteration:
            self._action = None
            done = self._on_action_done
            self._on_action_done = None
            if done:
                done()
        except CycleFault as e:
            self._action = None
            if self.state == HOMING:
                self.hw.motor.disable()
                self.fault = e.code
                self._set_state(HOME_FAILED, options=["retry"])
                self.hw.buzzer.play("fault")
                self._emit("fault", {"code": e.code, "text": faults.text(e.code), "cycle": None})
            else:
                self._pause(e.code)

    def _stop_sequence(self):
        if self._gen is not None:
            try:
                self._gen.close()
            except AttributeError:
                pass
        self._gen = None

    def _set_state(self, state, options, message=""):
        self.state = state
        self.options = list(options)
        self.message = message

    def _emit(self, event, data):
        data = dict(data)
        data["time_ms"] = timebase.now_ms()
        for fn in self._listeners:
            fn(event, data)
