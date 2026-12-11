"""
tests/test_core.py - checks the core logic (state machine, cycle, faults,
counting) against the simulated fixture. No hardware needed.

Laptop:  python3 -m tests.test_core
Pico:    import tests.test_core as t; t.run_all()
"""

import os

import config
import main
from tests import fsutil
from core import state_machine as sm
from core.counter import Counter
from util import timebase

COUNT_PATH = "test_count.json"
_app = None         # the App built by the current test
HOME_AND_START = [(1.0, "go", None), (7.0, "go", None)]


# ---------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------
def clean():
    fsutil.remove_tree("test_core_logs")
    for p in (COUNT_PATH, COUNT_PATH + ".tmp"):
        try:
            os.remove(p)
        except OSError:
            pass


def build(faults=None, events=None, selector="left", keep_count=False):
    if not keep_count:
        clean()
    scenario = [(0.0, "selector", selector)] + (events or [])
    global _app
    _app = main.App(faults=faults, scenario=scenario, counter_path=COUNT_PATH, log_dir="test_core_logs")
    hw, fx = _app.hw, _app.fixture
    log = []
    fx.add_listener(lambda event, data: log.append((event, data)))
    return hw, fx, log


def run_until(hw, fx, condition, max_s, every_tick=None):
    end = timebase.now_ms() + timebase.ms(max_s)
    while timebase.now_ms() < end:
        _app.tick()
        if every_tick:
            every_tick()
        if condition():
            return True
        timebase.sleep_ms(config.LOOP_PERIOD_MS)
    return False


def state_is(fx, state):
    return lambda: fx.state == state


def events(log, name):
    return [d for e, d in log if e == name]


def home_and_start(hw, fx):
    hw.world.load_scenario(HOME_AND_START)
    assert run_until(hw, fx, state_is(fx, sm.RUNNING), 20), "run did not start"


# ---------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------
def test_boot_is_safe_and_waits_for_go():
    hw, fx, log = build()
    run_until(hw, fx, lambda: False, 3)
    assert fx.state == sm.NEEDS_HOME
    assert not hw.power.is_on() and not hw.motor.is_enabled()
    assert not hw.solenoids.any_on()


def test_one_cycle_run():
    hw, fx, log = build()
    home_and_start(hw, fx)
    assert run_until(hw, fx, state_is(fx, sm.COMPLETE), 60)
    assert fx.counter.count == 1 and hw.world.shots_fired == 1
    assert [e for e, d in log] == ["run_started", "cycle_passed", "run_complete"]
    assert not fx.counter.active


def test_hundred_cycle_run():
    hw, fx, log = build(selector="center")
    home_and_start(hw, fx)
    assert run_until(hw, fx, state_is(fx, sm.COMPLETE), 3600)
    assert fx.counter.count == 100 and hw.world.shots_fired == 100
    assert len(events(log, "cycle_passed")) == 100


def test_each_fault_maps_to_the_right_code():
    expected = {
        "hub1_no_latch": "beam1_never_broke",
        "hub1_drops_early": "beam1_cleared_early",
        "hub2_no_latch": "beam2_never_broke",
        "hub2_drops_early": "beam2_cleared_early",
        "no_fire": "no_fire",
        "partial_fire": "partial_fire",
        "no_bang": "no_bang",
        "phantom_bang": "sensor_disagreement",
    }
    for sim_fault, code in expected.items():
        hw, fx, log = build(faults={sim_fault: 1})
        home_and_start(hw, fx)
        assert run_until(hw, fx, state_is(fx, sm.PAUSED), 60), sim_fault
        assert fx.fault == code, "{} gave {}".format(sim_fault, fx.fault)
        assert fx.options == ["hold", "retract", "disable"]
        assert events(log, "fault")[0]["code"] == code
        assert not hw.solenoids.any_on()


def test_continued_presence_beam1_lost():
    old = config.SIM_HUB_DROP_S
    config.SIM_HUB_DROP_S = config.BEAM_HOLD_S + 1.5    # slips out after its hold check
    try:
        hw, fx, log = build(faults={"hub1_drops_early": 1})
        home_and_start(hw, fx)
        assert run_until(hw, fx, state_is(fx, sm.PAUSED), 60)
        assert fx.fault == "beam1_lost"
    finally:
        config.SIM_HUB_DROP_S = old


def test_fault_retract_resume_completes():
    hw, fx, log = build(faults={"hub2_no_latch": 1},
                        events=[(0.0, "choose", "retract"), (0.0, "choose", "resume")])
    home_and_start(hw, fx)
    assert run_until(hw, fx, state_is(fx, sm.COMPLETE), 120)
    assert fx.counter.count == 1
    assert len(events(log, "fault")) == 1 and len(events(log, "resumed")) == 1


def test_motor_fault_menu_has_no_hold():
    hw, fx, log = build(faults={"motor_fault": 1})
    home_and_start(hw, fx)
    assert run_until(hw, fx, state_is(fx, sm.PAUSED), 60)
    assert fx.fault == "motor_timeout"
    assert fx.options == ["retract", "disable"]
    assert not fx.choose("hold")
    fx.choose("retract")
    assert run_until(hw, fx, lambda: fx.options == ["resume", "abort"], 30)
    assert hw.world.arm_position == config.POS_REST


def test_buzzer_rules():
    hw, fx, log = build(faults={"no_bang": 2}, selector="center")
    sounded_while_running = []

    def check():
        if fx.state == sm.RUNNING and hw.buzzer.sounding:
            sounded_while_running.append(timebase.now_ms())

    home_and_start(hw, fx)
    assert run_until(hw, fx, state_is(fx, sm.PAUSED), 120, every_tick=check)
    assert hw.buzzer.is_playing(), "fault must sound the buzzer"
    fx.choose("retract")
    assert not hw.buzzer.is_playing(), "a menu choice silences it"
    assert not sounded_while_running, "buzzer must never sound during a cycle"


def test_stop_pauses_without_alert_or_buzzer():
    hw, fx, log = build(events=[(12.0, "stop", True)])
    home_and_start(hw, fx)
    assert run_until(hw, fx, state_is(fx, sm.PAUSED), 30)
    assert fx.fault == "stopped"
    assert fx.options == ["hold", "retract", "disable"]
    assert not events(log, "fault") and len(events(log, "stopped")) == 1
    assert not hw.buzzer.is_playing()
    assert not hw.solenoids.any_on()


def test_resume_refused_while_stop_held():
    hw, fx, log = build(events=[(12.0, "stop", True)])
    home_and_start(hw, fx)
    run_until(hw, fx, state_is(fx, sm.PAUSED), 30)
    fx.choose("hold")
    assert not fx.choose("resume")
    hw.world.stop_pressed = False
    run_until(hw, fx, lambda: False, 0.1)
    assert fx.choose("resume")


def test_estop_mid_run_then_resume():
    hw, fx, log = build(events=[(12.0, "estop", True), (16.0, "estop", False)])
    home_and_start(hw, fx)
    assert run_until(hw, fx, state_is(fx, sm.ESTOP), 30)
    assert not hw.power.is_on() and not hw.motor.is_enabled()
    assert not hw.solenoids.any_on() and hw.buzzer.is_playing()
    assert len(events(log, "estop")) == 1
    assert not fx.choose("confirm"), "confirm must wait for release"
    assert run_until(hw, fx, lambda: not hw.inputs.estop_active(), 10)
    assert fx.choose("confirm")
    assert run_until(hw, fx, lambda: fx.options == ["resume", "abort"], 20)
    assert hw.power.is_on() and hw.motor.is_ready()
    fx.choose("resume")
    assert run_until(hw, fx, state_is(fx, sm.COMPLETE), 60)
    assert fx.counter.count == 1


def test_estop_releases_to_setup_when_idle():
    hw, fx, log = build(events=[(1.0, "go", None), (8.0, "estop", True),
                                (9.0, "estop", False), (0.0, "choose", "confirm")])
    assert run_until(hw, fx, state_is(fx, sm.ESTOP), 20)
    assert run_until(hw, fx, state_is(fx, sm.SETUP), 20)


def test_selectors_locked_during_run():
    hw, fx, log = build(events=[(10.0, "selector", "right"), (10.0, "fire_side", "back")])
    home_and_start(hw, fx)
    run_until(hw, fx, lambda: False, 5)
    st = fx.status()
    assert st["target"] == 1 and st["fire_side"] == "front"
    assert run_until(hw, fx, state_is(fx, sm.COMPLETE), 60)
    fx.choose("done")
    assert fx.status()["target"] == 5000, "setup shows the live selector again"


def test_go_ignored_while_running_and_bad_selector_blocks_start():
    hw, fx, log = build(events=[(12.0, "go", None)])
    home_and_start(hw, fx)
    assert run_until(hw, fx, state_is(fx, sm.COMPLETE), 60)
    assert len(events(log, "run_started")) == 1
    fx.choose("done")
    real = hw.inputs.selector_position
    hw.inputs.selector_position = lambda: None
    hw.world.load_scenario([(0.1, "go", None)])
    run_until(hw, fx, lambda: False, 1)
    hw.inputs.selector_position = real
    assert fx.state == sm.SETUP and "selector" in fx.message


def test_abort_returns_to_setup():
    hw, fx, log = build(faults={"no_fire": 1}, selector="center",
                        events=[(0.0, "choose", "retract"), (0.0, "choose", "abort")])
    home_and_start(hw, fx)
    assert run_until(hw, fx, state_is(fx, sm.SETUP), 60)
    assert not fx.counter.active
    assert events(log, "run_aborted")[0]["target"] == 100


def test_power_loss_offers_resume():
    clean()
    c = Counter(COUNT_PATH, config.COUNT_SAVE_EVERY_N)
    c.start(5, "back")
    for _ in range(3):
        c.add_pass()
    c.save()
    hw, fx, log = build(keep_count=True, events=[(1.0, "go", None)])
    assert run_until(hw, fx, state_is(fx, sm.PAUSED), 20)
    assert fx.fault == "power_loss" and fx.options == ["resume", "abort"]
    assert not events(log, "fault"), "no alert for a recovered run"
    fx.choose("resume")
    assert run_until(hw, fx, state_is(fx, sm.COMPLETE), 120)
    assert fx.counter.count == 5 and hw.world.shots_fired == 2


def test_stop_during_homing_returns_to_start():
    hw, fx, log = build(events=[(1.0, "go", None), (3.0, "stop", True)])
    assert run_until(hw, fx, state_is(fx, sm.NEEDS_HOME), 10, )
    run_until(hw, fx, lambda: False, 1)
    assert fx.state == sm.NEEDS_HOME and not hw.motor.is_enabled()


def test_homing_failure_and_retry():
    old = config.HOMING_TIMEOUT_S
    config.HOMING_TIMEOUT_S = 1.0       # shorter than the simulated homing
    try:
        hw, fx, log = build(events=[(1.0, "go", None)])
        assert run_until(hw, fx, state_is(fx, sm.HOME_FAILED), 20)
        assert fx.options == ["retry"] and events(log, "fault")[0]["code"] == "home_timeout"
    finally:
        config.HOMING_TIMEOUT_S = old
    fx.choose("retry")
    assert run_until(hw, fx, state_is(fx, sm.SETUP), 20)


def test_count_saved_on_pause():
    hw, fx, log = build(faults={"no_bang": 2}, selector="center")
    home_and_start(hw, fx)
    assert run_until(hw, fx, state_is(fx, sm.PAUSED), 120)
    c = Counter(COUNT_PATH, 1)
    assert c.load() and c.count == 1 and c.target == 100


# ---------------------------------------------------------------------
# Runner
# ---------------------------------------------------------------------
TESTS = [
    test_boot_is_safe_and_waits_for_go,
    test_one_cycle_run,
    test_hundred_cycle_run,
    test_each_fault_maps_to_the_right_code,
    test_continued_presence_beam1_lost,
    test_fault_retract_resume_completes,
    test_motor_fault_menu_has_no_hold,
    test_buzzer_rules,
    test_stop_pauses_without_alert_or_buzzer,
    test_resume_refused_while_stop_held,
    test_estop_mid_run_then_resume,
    test_estop_releases_to_setup_when_idle,
    test_selectors_locked_during_run,
    test_go_ignored_while_running_and_bad_selector_blocks_start,
    test_abort_returns_to_setup,
    test_power_loss_offers_resume,
    test_stop_during_homing_returns_to_start,
    test_homing_failure_and_retry,
    test_count_saved_on_pause,
]


def run_all():
    passed = 0
    for test in TESTS:
        try:
            test()
            print("PASS  " + test.__name__)
            passed += 1
        except AssertionError as e:
            print("FAIL  {}: {}".format(test.__name__, e))
    clean()
    print("\n{}/{} passed".format(passed, len(TESTS)))
    return passed == len(TESTS)


if __name__ == "__main__":
    run_all()
