"""
sim/scenarios.py - ready-made operator scripts for trying the full program
in simulation:  python3 -m tools.run_sim <name>

Each scenario is (faults, events). Events are (seconds, action, value);
see sim/world.py. "choose" entries queue up and are applied in order as
soon as the menu offers them, so they can all be listed at time 0.
"""

# Press Go at 1 s to home (takes POWER_UP_S + SIM_HOMING_S = 5 s), then
# Go at 7 s to start the run.
_HOME_AND_START = [(1.0, "go", None), (7.0, "go", None)]

SCENARIOS = {
    "one_cycle": (
        {},
        [(0.0, "selector", "left")] + _HOME_AND_START,
    ),
    "hundred_cycles": (
        {},
        [(0.0, "selector", "center")] + _HOME_AND_START,
    ),
    "fault_retract_resume": (
        {"hub1_no_latch": 3},
        [(0.0, "selector", "center"), (0.0, "choose", "retract"),
         (0.0, "choose", "resume")] + _HOME_AND_START,
    ),
    "motor_fault": (
        {"motor_fault": 1},
        [(0.0, "selector", "left"), (0.0, "choose", "retract"),
         (0.0, "choose", "resume")] + _HOME_AND_START,
    ),
    "stop_hold_resume": (
        {},
        [(0.0, "selector", "left"), (12.0, "stop", True), (13.0, "stop", False),
         (0.0, "choose", "hold"), (0.0, "choose", "resume")] + _HOME_AND_START,
    ),
    "estop_mid_run": (
        {},
        [(0.0, "selector", "center"), (30.0, "estop", True), (40.0, "estop", False),
         (0.0, "choose", "confirm"), (0.0, "choose", "resume")] + _HOME_AND_START,
    ),
}
