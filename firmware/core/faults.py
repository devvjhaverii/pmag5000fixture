"""
core/faults.py - every fault the fixture can raise, and the operator's
options for each. Matches "Fault handling" in the spec.

Each fault has a KIND, which decides the menu:
  process - motor healthy:        Hold / Retract / Disable
  stop    - operator pressed Stop: same menu, but no alert and no buzzer
  motor   - ClearPath shut down:  Retract / Disable (Hold is impossible)
  resume  - run interrupted:      Resume / Abort
E-stop and homing failures are handled by the state machine.

To add a fault: add one line to FAULTS, then raise CycleFault("its_code").
"""

FAULTS = {
    # code:                  (kind,      text shown on screen and in alerts)
    "beam1_never_broke":     ("process", "Hub 1 not detected after the first cock"),
    "beam1_cleared_early":   ("process", "Hub 1 did not stay in place for the hold time"),
    "beam1_lost":            ("process", "Hub 1 left its position before firing"),
    "beam2_never_broke":     ("process", "Hub 2 not detected after the second cock"),
    "beam2_cleared_early":   ("process", "Hub 2 did not stay in place for the hold time"),
    "beam2_lost":            ("process", "Hub 2 left its position before firing"),
    "no_fire":               ("process", "Trigger pressed but neither hub fired"),
    "partial_fire":          ("process", "Only one hub fired"),
    "no_bang":               ("process", "Hubs fired but no bang was heard"),
    "sensor_disagreement":   ("process", "Bang heard but the hubs did not fire"),
    "solenoid_limit":        ("process", "A solenoid hit its safety time limit"),
    "motor_timeout":         ("motor",   "Motor did not finish a move (motor fault)"),
    "home_timeout":          ("motor",   "Motor did not finish homing"),
    "stopped":               ("stop",    "Stopped by operator"),
    "estop":                 ("resume",  "E-stop was pressed"),
    "power_loss":            ("resume",  "Run interrupted by a power loss"),
}


class CycleFault(Exception):
    """Raised inside a sequence; the state machine turns it into a pause."""

    def __init__(self, code):
        super().__init__(code)
        self.code = code


def kind(code):
    return FAULTS[code][0]


def text(code):
    return FAULTS[code][1]


def first_menu(code):
    """Options offered as soon as the fixture pauses."""
    k = kind(code)
    if k in ("process", "stop"):
        return ["hold", "retract", "disable"]
    if k == "motor":
        return ["retract", "disable"]
    return ["resume", "abort"]


def menu_after(choice):
    """Options after the operator picks Hold, Retract or Disable."""
    if choice == "hold":
        return ["resume", "retract", "disable"]
    return ["resume", "abort"]
