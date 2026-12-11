"""
ui/samples.py - one example "view" for every screen. Used by the screen
preview tool and the layout tests, so every screen is checked and can be
looked at without hardware.
"""

_BASE = {
    "state": "setup", "count": 0, "target": 100, "fire_side": "front",
    "run_active": False, "step": 0, "step_name": "", "fault": None,
    "fault_text": "", "options": [], "busy": False, "message": "",
    "fixture_name": "ProMag fixture", "elapsed_s": None, "eta_s": None,
    "last_run": "", "estop_released": False, "modal": None, "cal_step": None,
    "wifi": None,
}


def _v(**changes):
    v = dict(_BASE)
    v.update(changes)
    return v


SAMPLES = [
    ("Power on: clear the fixture", _v(state="needs_home")),
    ("Homing", _v(state="homing", message="Homing")),
    ("Homing failed", _v(state="home_failed", fault="home_timeout",
                         fault_text="Motor did not finish homing", options=["retry"])),
    ("Setup", _v(state="setup", target=5000, fire_side="back",
                 last_run="Last run: complete, 100/100", wifi=True)),
    ("Setup: selector fault", _v(state="setup", target=None, message="Cycle selector wiring fault")),
    ("Running", _v(state="running", run_active=True, count=1287, target=5000, step=4,
                   step_name="Check hub 1", elapsed_s=14950, eta_s=43170, wifi=True)),
    ("Fault", _v(state="paused", run_active=True, count=1286, target=5000,
                 fault="beam1_cleared_early",
                 fault_text="Hub 1 did not stay in place for the hold time",
                 options=["hold", "retract", "disable"])),
    ("Fault: after Disable", _v(state="paused", run_active=True, count=1286, target=5000,
                                fault="no_bang", fault_text="Hubs fired but no bang was heard",
                                options=["resume", "abort"],
                                message="Motor disabled: the lever spring may move the arm")),
    ("Motor fault", _v(state="paused", run_active=True, count=40, target=100,
                       fault="motor_timeout",
                       fault_text="Motor did not finish a move (motor fault)",
                       options=["retract", "disable"])),
    ("Stopped", _v(state="paused", run_active=True, count=12, target=100, fault="stopped",
                   fault_text="Stopped by operator", options=["hold", "retract", "disable"])),
    ("Retracting (busy)", _v(state="paused", run_active=True, count=12, target=100,
                             fault="stopped", fault_text="Stopped by operator", busy=True,
                             message="Retracting")),
    ("E-stop pressed", _v(state="estop", run_active=True, count=37, target=100,
                          options=["confirm"], estop_released=False)),
    ("E-stop released", _v(state="estop", run_active=True, count=37, target=100,
                           options=["confirm"], estop_released=True)),
    ("After E-stop", _v(state="paused", run_active=True, count=37, target=100, fault="estop",
                        fault_text="E-stop was pressed", options=["resume", "abort"])),
    ("After power loss", _v(state="paused", run_active=True, count=2210, target=5000,
                            fault="power_loss", fault_text="Run interrupted by a power loss",
                            options=["resume", "abort"])),
    ("Abort confirm", _v(state="paused", run_active=True, count=37, target=100,
                         modal="abort_confirm")),
    ("Complete", _v(state="complete", count=5000, target=5000, elapsed_s=58130,
                    options=["done"])),
    ("Touch calibration", _v(state="needs_home", cal_step=1)),
]
