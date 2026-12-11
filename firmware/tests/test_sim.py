"""
tests/test_sim.py - checks that the simulated hardware behaves like the
real fixture should. Runs with no hardware and no extra libraries.

Laptop:  from the project folder,  python3 -m tests.test_sim
Pico:    import tests.test_sim  (then call tests.test_sim.run_all())

Each test drives the drivers by hand, the way the core logic will in
step 3.
"""

import config
from hardware import build_hardware
from util import timebase


# ---------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------
def fresh(faults=None, scenario=None):
    return build_hardware(config, faults=faults, scenario=scenario, echo_display=False)


def run_for(hw, seconds):
    end = timebase.now_ms() + timebase.ms(seconds)
    while timebase.now_ms() < end:
        hw.update()
        timebase.sleep_ms(config.LOOP_PERIOD_MS)


def wait_until(hw, condition, timeout_s):
    """Run the loop until condition() is True. Returns True, or False on timeout."""
    end = timebase.now_ms() + timebase.ms(timeout_s)
    while timebase.now_ms() < end:
        hw.update()
        if condition():
            return True
        timebase.sleep_ms(config.LOOP_PERIOD_MS)
    return False


def power_up_and_home(hw):
    hw.power.on()
    hw.motor.enable()
    assert wait_until(hw, hw.motor.is_ready, config.HOMING_TIMEOUT_S), "homing timed out"


def move(hw, position):
    hw.motor.move_to(position)
    return wait_until(hw, hw.motor.is_ready, config.MOVE_TIMEOUT_S)


def pulse_and_wait(hw, name, seconds):
    hw.solenoids.pulse(name, seconds)
    run_for(hw, seconds + 0.05)


def cock_and_check(hw, position, beam):
    """Cock, release, then require the beam to break and hold BEAM_HOLD_S."""
    assert move(hw, position), "cock move failed"
    assert move(hw, config.POS_REST), "release move failed"
    if not wait_until(hw, lambda: hw.beams.is_broken(beam), config.BEAM_BREAK_TIMEOUT_S):
        return "never broke"
    start = timebase.now_ms()
    while timebase.elapsed_ms(start) < timebase.ms(config.BEAM_HOLD_S):
        hw.update()
        if not hw.beams.is_broken(beam):
            return "cleared early"
        timebase.sleep_ms(config.LOOP_PERIOD_MS)
    return "ok"


def fire_and_check(hw, side):
    """Fire; both beams must clear and the mic must hear the bang."""
    hw.mic.arm()
    hw.solenoids.pulse("main_" + side, config.FIRE_PULSE_S)
    window = max(config.BEAMS_CLEAR_WINDOW_S, config.BANG_WINDOW_S)
    wait_until(hw, lambda: (not hw.beams.is_broken("beam1")
                            and not hw.beams.is_broken("beam2")
                            and hw.mic.heard()), window)
    beams_clear = not hw.beams.is_broken("beam1") and not hw.beams.is_broken("beam2")
    heard = hw.mic.heard()
    hw.mic.disarm()
    run_for(hw, config.FIRE_PULSE_S)
    return beams_clear, heard


def one_cycle(hw, side="front"):
    """The 11-step cycle from the spec, by hand. Returns 'ok' or a fault."""
    pulse_and_wait(hw, "safety_on", config.SAFETY_PULSE_S)
    r = cock_and_check(hw, config.POS_COCK_1, "beam1")
    if r != "ok":
        return "beam1 " + r
    r = cock_and_check(hw, config.POS_COCK_2, "beam2")
    if r != "ok":
        return "beam2 " + r
    pulse_and_wait(hw, "safety_off", config.SAFETY_PULSE_S)
    beams_clear, heard = fire_and_check(hw, side)
    if not beams_clear:
        return "beams did not clear"
    if not heard:
        return "no bang"
    return "ok"


# ---------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------
def test_homing():
    hw = fresh()
    assert not hw.motor.is_ready(), "motor ready before power"
    power_up_and_home(hw)
    assert hw.world.arm_position == config.POS_REST


def test_full_cycle_front_and_back():
    hw = fresh()
    power_up_and_home(hw)
    assert one_cycle(hw, "front") == "ok"
    assert one_cycle(hw, "back") == "ok"
    assert hw.world.shots_fired == 2


def test_ten_cycles():
    hw = fresh()
    power_up_and_home(hw)
    for i in range(10):
        result = one_cycle(hw)
        assert result == "ok", "cycle {} failed: {}".format(i + 1, result)


def test_fault_hub1_no_latch():
    hw = fresh(faults={"hub1_no_latch": 1})
    power_up_and_home(hw)
    assert one_cycle(hw) == "beam1 never broke"


def test_fault_hub2_drops_early():
    hw = fresh(faults={"hub2_drops_early": 1})
    power_up_and_home(hw)
    assert one_cycle(hw) == "beam2 cleared early"


def test_fault_injected_on_third_attempt_only():
    hw = fresh(faults={"no_fire": 3})
    power_up_and_home(hw)
    assert one_cycle(hw) == "ok"
    assert one_cycle(hw) == "ok"
    assert one_cycle(hw) == "beams did not clear"


def test_fault_partial_fire():
    hw = fresh(faults={"partial_fire": 1})
    power_up_and_home(hw)
    assert one_cycle(hw) == "beams did not clear"


def test_fault_no_bang():
    hw = fresh(faults={"no_bang": 1})
    power_up_and_home(hw)
    assert one_cycle(hw) == "no bang"


def test_safety_on_blocks_firing():
    hw = fresh()
    power_up_and_home(hw)
    pulse_and_wait(hw, "safety_on", config.SAFETY_PULSE_S)
    assert cock_and_check(hw, config.POS_COCK_1, "beam1") == "ok"
    beams_clear, heard = fire_and_check(hw, "front")   # safety still on
    assert not heard and hw.world.shots_fired == 0


def test_motor_fault_and_clear():
    hw = fresh(faults={"motor_fault": 1})
    power_up_and_home(hw)
    pulse_and_wait(hw, "safety_on", config.SAFETY_PULSE_S)
    assert not move(hw, config.POS_COCK_1), "move should time out on a motor fault"
    # Clear by toggling Enable: the motor re-homes and is usable again.
    hw.motor.disable()
    run_for(hw, config.ENABLE_TOGGLE_MS / 1000)
    hw.motor.enable()
    assert wait_until(hw, hw.motor.is_ready, config.HOMING_TIMEOUT_S)
    assert move(hw, config.POS_COCK_1)


def test_enable_never_launches_a_cock_move():
    """Safety rule: re-enabling selects rest first, so the arm parks at rest."""
    hw = fresh()
    power_up_and_home(hw)
    hw.motor.move_to(config.POS_COCK_1)     # left selected...
    hw.motor.disable()                      # ...then disabled mid-move
    run_for(hw, config.ENABLE_TOGGLE_MS / 1000)
    hw.motor.enable()
    assert wait_until(hw, hw.motor.is_ready, config.HOMING_TIMEOUT_S)
    run_for(hw, 2.0)
    assert hw.world.arm_position == config.POS_REST
    assert hw.motor.target() == config.POS_REST


def test_estop_cuts_motor_and_solenoids():
    hw = fresh(scenario=[(5.0, "estop", True)])
    power_up_and_home(hw)
    run_for(hw, 2.5)                       # past the scenario's E-stop at 5 s
    assert hw.inputs.estop_active()
    assert not hw.motor.is_ready()
    pulse_and_wait(hw, "safety_on", config.SAFETY_PULSE_S)
    assert not hw.world.safety_on, "solenoid acted with no power"


def test_estop_release_needs_rehome():
    hw = fresh(scenario=[(4.0, "estop", True), (5.0, "estop", False)])
    power_up_and_home(hw)
    run_for(hw, 3.0)
    assert not hw.inputs.estop_active()
    assert not hw.motor.is_ready(), "must not be ready before re-enable"
    hw.motor.disable()
    run_for(hw, config.ENABLE_TOGGLE_MS / 1000)
    hw.motor.enable()
    assert wait_until(hw, hw.motor.is_ready, config.HOMING_TIMEOUT_S)


def test_solenoid_hard_limit():
    hw = fresh()
    hw.power.on()
    hw.solenoids.on("main_front")
    run_for(hw, config.SOLENOID_MAX_ON_S + 0.2)
    assert not hw.solenoids.is_on("main_front")
    assert hw.solenoids.limit_trips == ["main_front"]


def test_selectors_and_go():
    hw = fresh(scenario=[
        (0.1, "selector", "left"), (0.3, "selector", "right"),
        (0.5, "fire_side", "back"), (0.7, "go", None),
    ])
    assert hw.inputs.cycle_target() == 100
    run_for(hw, 0.2)
    assert hw.inputs.cycle_target() == 1
    run_for(hw, 0.2)
    assert hw.inputs.cycle_target() == 5000
    assert hw.inputs.fire_side() == "front"
    run_for(hw, 0.2)
    assert hw.inputs.fire_side() == "back"
    run_for(hw, 0.3)
    assert hw.inputs.go_pressed()
    assert not hw.inputs.go_pressed(), "one press must give one event"


def test_display_records_drawing():
    hw = fresh()
    d = hw.display
    d.fill((0, 0, 0))
    d.text("HELLO", 10, 10, (255, 255, 255), 2)
    assert d.texts() == ["HELLO"] and d.full_redraws == 1


def test_buzzer_complete_pattern_stops():
    hw = fresh()
    hw.buzzer.play("complete")
    run_for(hw, 2.0)
    assert not hw.buzzer.is_playing() and not hw.buzzer.sounding


# ---------------------------------------------------------------------
# Runner (no pytest needed, so it also runs on the Pico)
# ---------------------------------------------------------------------
TESTS = [
    test_homing,
    test_full_cycle_front_and_back,
    test_ten_cycles,
    test_fault_hub1_no_latch,
    test_fault_hub2_drops_early,
    test_fault_injected_on_third_attempt_only,
    test_fault_partial_fire,
    test_fault_no_bang,
    test_safety_on_blocks_firing,
    test_motor_fault_and_clear,
    test_enable_never_launches_a_cock_move,
    test_estop_cuts_motor_and_solenoids,
    test_estop_release_needs_rehome,
    test_solenoid_hard_limit,
    test_selectors_and_go,
    test_display_records_drawing,
    test_buzzer_complete_pattern_stops,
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
    print("\n{}/{} passed".format(passed, len(TESTS)))
    return passed == len(TESTS)


if __name__ == "__main__":
    run_all()
