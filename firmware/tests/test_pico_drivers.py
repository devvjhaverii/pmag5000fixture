"""
tests/test_pico_drivers.py - checks the REAL Pico drivers against stand-in
hardware (tests/fake_pico.py): pin levels at start-up, polarity handling,
the bytes sent to the display and touch controller, and a full program
start on a "Pico". This proves the code does what it intends; the
bring-up scripts check it against the real parts.

Laptop:  python3 -m tests.test_pico_drivers
"""

from tests import fake_pico
fake_pico.install()                                 # before any drivers.pico import

import os

import config
import pins
from tests.fake_pico import FakePin, FakeSPI, FakeADC
from util import timebase

TOUCH_CAL = "test_pico_touch_cal.json"
COUNT = "test_pico_count.json"
LOGS = "test_pico_logs"

# What the wiring presents at rest (see the spec's interface circuits).
IDLE = {
    pins.GO_BUTTON: 1, pins.STOP_BUTTON: 0, pins.ESTOP_SENSE: 0,
    pins.CYCLE_SELECT_A: 1, pins.CYCLE_SELECT_B: 1, pins.FIRE_SELECT: 1,
    pins.IR_BEAM_1: 0, pins.IR_BEAM_2: 0, pins.CLEARPATH_HLFB: 1, pins.MIC_DIGITAL: 0,
}
OUTPUTS_LOW = (pins.MAIN_SOLENOID_FRONT, pins.MAIN_SOLENOID_BACK,
               pins.SIDE_SOLENOID_SAFETY_ON, pins.SIDE_SOLENOID_SAFETY_OFF,
               pins.CLEARPATH_ENABLE, pins.CLEARPATH_INPUT_A, pins.CLEARPATH_INPUT_B,
               pins.RELAY_BOX_CONTROL, pins.BUZZER)


# ---------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------
class RealConfig:
    """config.py with SIMULATION off, restored afterwards."""

    def __enter__(self):
        self.saved = (config.SIMULATION, config.TOUCH_CAL_FILE)
        config.SIMULATION = False
        config.TOUCH_CAL_FILE = TOUCH_CAL
        return config

    def __exit__(self, *exc):
        config.SIMULATION, config.TOUCH_CAL_FILE = self.saved
        return False


def fresh():
    fake_pico.reset()
    FakePin.levels = dict(IDLE)
    FakeSPI.dc_gpio = pins.LCD_DC
    timebase.use_virtual_clock()
    for p in (TOUCH_CAL, COUNT, COUNT + ".tmp"):
        try:
            os.remove(p)
        except OSError:
            pass


def real_hw():
    from hardware import build_hardware
    with RealConfig():
        return build_hardware(config)


def pin(n):
    return FakePin.registry[n]


def run(hw, seconds):
    end = timebase.now_ms() + timebase.ms(seconds)
    while timebase.now_ms() < end:
        hw.update()
        timebase.sleep_ms(config.LOOP_PERIOD_MS)


def commands():
    """[(command, data)] decoded from the SPI log (DC low = command byte)."""
    out = []
    for dc, data in FakeSPI.log:
        if dc == 0:
            out.append([data[0], b""])
        elif out:
            out[-1][1] += data
    return out


def touch_responder(z, xs, ys):
    xs, ys = list(xs), list(ys)

    def respond(tx):
        cmd = tx[0]
        v = z if cmd == 0xB0 else (xs.pop(0) if cmd == 0xD0 else ys.pop(0))
        v <<= 3
        return bytes((0, (v >> 8) & 0xFF, v & 0xFF))
    return respond


# ---------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------
def test_every_power_output_starts_low_and_cs_high():
    fresh()
    real_hw()
    for n in OUTPUTS_LOW:
        assert pin(n).value() == 0, "GP{} not low at start".format(n)
        assert 1 not in pin(n).history, "GP{} pulsed high during start-up".format(n)
    assert pin(pins.LCD_CS).value() == 1 and pin(pins.TOUCH_CS).value() == 1


def test_solenoid_pulse_and_hard_limit_on_real_pins():
    fresh()
    hw = real_hw()
    hw.solenoids.pulse("safety_on", 1.0)
    assert pin(pins.SIDE_SOLENOID_SAFETY_ON).value() == 1
    run(hw, 1.05)
    assert pin(pins.SIDE_SOLENOID_SAFETY_ON).value() == 0
    hw.solenoids.on("main_back")
    run(hw, config.SOLENOID_MAX_ON_S + 0.1)
    assert pin(pins.MAIN_SOLENOID_BACK).value() == 0 and hw.solenoids.limit_trips == ["main_back"]


def test_clearpath_pins_and_hlfb_polarity():
    fresh()
    hw = real_hw()
    hw.motor.move_to(config.POS_COCK_1)
    hw.motor.enable()                               # must select rest first
    assert pin(pins.CLEARPATH_ENABLE).value() == 1
    assert (pin(pins.CLEARPATH_INPUT_A).value(), pin(pins.CLEARPATH_INPUT_B).value()) == (0, 0)
    hw.motor.move_to(config.POS_COCK_1)
    assert (pin(pins.CLEARPATH_INPUT_A).value(), pin(pins.CLEARPATH_INPUT_B).value()) == (1, 0)
    hw.motor.move_to(config.POS_COCK_2)
    assert (pin(pins.CLEARPATH_INPUT_A).value(), pin(pins.CLEARPATH_INPUT_B).value()) == (0, 1)
    run(hw, 0.1)
    assert not hw.motor.is_ready(), "HLFB high = not asserted"
    FakePin.levels[pins.CLEARPATH_HLFB] = config.HLFB_ASSERTED_LEVEL
    assert hw.motor.is_ready()


def test_inputs_polarity_and_selectors():
    fresh()
    hw = real_hw()
    run(hw, 0.1)
    assert not hw.inputs.stop_active() and not hw.inputs.estop_active()
    assert hw.inputs.cycle_target() == 100 and hw.inputs.fire_side() == "back"
    FakePin.levels[pins.CYCLE_SELECT_A] = 0
    FakePin.levels[pins.FIRE_SELECT] = 0
    FakePin.levels[pins.STOP_BUTTON] = 1             # NC opens when pressed
    FakePin.levels[pins.ESTOP_SENSE] = 1
    FakePin.levels[pins.GO_BUTTON] = 0
    run(hw, 0.1)
    assert hw.inputs.cycle_target() == 1 and hw.inputs.fire_side() == "front"
    assert hw.inputs.stop_active() and hw.inputs.estop_active() and hw.inputs.go_pressed()


def test_beams_polarity():
    fresh()
    hw = real_hw()
    run(hw, 0.05)
    assert not hw.beams.is_broken("beam1")
    FakePin.levels[pins.IR_BEAM_1] = config.BEAM_BROKEN_LEVEL
    run(hw, 0.05)
    assert hw.beams.is_broken("beam1") and not hw.beams.is_broken("beam2")


def test_mic_interrupt_latches_a_short_bang():
    fresh()
    hw = real_hw()
    hw.mic.arm()
    pin(pins.MIC_DIGITAL).fire()                    # edge came and went between passes
    assert pin(pins.MIC_DIGITAL).value() != config.MIC_DIGITAL_ACTIVE_LEVEL
    hw.mic.update()
    assert hw.mic.heard()


def test_mic_analog_burst_catches_a_peak():
    fresh()
    from drivers.pico.mic import PicoMic
    mic = PicoMic(pins.MIC_DIGITAL, pins.MIC_ANALOG, 1, "analog", 8000, 32)
    FakeADC.readings[pins.MIC_ANALOG] = [32768] * 32 + [32800] * 10 + [52000] + [32768]
    mic.arm()
    mic.update()
    assert mic.heard()


def test_display_start_up_commands():
    fresh()
    real_hw()
    cmds = [c for c, _ in commands()]
    assert cmds[:5] == [0x01, 0x11, 0x3A, 0x36, 0x29], cmds[:5]
    data = dict((c, d) for c, d in commands()[:5])
    assert data[0x3A] == b"\x66", "18-bit color"
    expect = 0x20 | (0x08 if config.DISPLAY_BGR else 0)
    assert data[0x36] == bytes((expect,)), "rotation 1 + BGR"


def test_fill_rect_window_and_pixel_bytes():
    fresh()
    hw = real_hw()
    FakeSPI.log = []
    hw.display.fill_rect(10, 20, 5, 4, (255, 0, 0))
    cmds = commands()
    assert cmds[0] == [0x2A, bytes((0, 10, 0, 14))]
    assert cmds[1] == [0x2B, bytes((0, 20, 0, 23))]
    assert cmds[2][0] == 0x2C and cmds[2][1] == b"\xfc\x00\x00" * 20


def test_text_block_size_and_colors():
    fresh()
    hw = real_hw()
    FakeSPI.log = []
    hw.display.text("AB", 0, 0, (255, 255, 255), 2, (0, 0, 0))
    pixels = commands()[2][1]
    assert len(pixels) == (2 * 8 * 2) * (8 * 2) * 3
    assert b"\xfc\xfc\xfc" in pixels and b"\x00\x00\x00" in pixels


def test_text_is_clipped_at_the_screen_edge():
    fresh()
    hw = real_hw()
    FakeSPI.log = []
    hw.display.text("TOO LONG FOR THE EDGE", 440, 0, (255, 255, 255), 2, (0, 0, 0))
    window = commands()[0][1]
    x1 = (window[2] << 8) | window[3]
    assert x1 <= 479, "window ran past the screen: {}".format(x1)


def test_touch_pressure_and_median():
    fresh()
    hw = real_hw()
    FakeSPI.responder = touch_responder(50, [], [])
    assert hw.touch._read_point() is None, "light pressure = no touch"
    FakeSPI.responder = touch_responder(800, [1000, 1002, 999, 4000, 1001],
                                        [2000, 2003, 1, 2001, 2002])
    assert hw.touch._read_point() == (1001, 2001), "median rejects the outliers"


def test_spi_speed_switches_between_display_and_touch():
    fresh()
    hw = real_hw()
    FakeSPI.responder = touch_responder(0, [], [])
    hw.touch._read_point()
    assert FakeSPI.instances[-1].baudrate == config.TOUCH_SPI_BAUD
    hw.display.fill_rect(0, 0, 1, 1, (0, 0, 0))
    assert FakeSPI.instances[-1].baudrate == config.DISPLAY_SPI_BAUD


def test_passive_buzzer_uses_pwm():
    fresh()
    from drivers.pico.buzzer import PicoBuzzer
    b = PicoBuzzer(pins.BUZZER, "passive", 2650)
    b.play("fault")
    assert b._pwm.duty == 32768 and b._pwm.hz == 2650
    b.stop()
    assert b._pwm.duty == 0


def test_whole_program_starts_on_a_fake_pico():
    fresh()
    import main
    with RealConfig():
        app = main.App(counter_path=COUNT, log_dir=LOGS)
        assert app.ui.cal_step == 0, "real touch must be calibrated first"
        assert not app.notifier.enabled(), "no fixture_secrets.py -> alerts off"
        for _ in range(50):
            app.tick()
            timebase.sleep_ms(config.LOOP_PERIOD_MS)
        assert app.fixture.state == "needs_home"
        assert sum(len(d) for _, d in FakeSPI.log) > 100000, "screen was drawn"
        app.ui.cal_step = None                      # skip calibration for this test
        FakePin.levels[pins.GO_BUTTON] = 0          # press GO: home
        for _ in range(20):
            app.tick()
            timebase.sleep_ms(config.LOOP_PERIOD_MS)
        FakePin.levels[pins.GO_BUTTON] = 1
        end = timebase.now_ms() + timebase.ms(config.POWER_UP_S + 0.5)
        while timebase.now_ms() < end:
            app.tick()
            timebase.sleep_ms(config.LOOP_PERIOD_MS)
        assert pin(pins.RELAY_BOX_CONTROL).value() == 1, "relay box on"
        assert pin(pins.CLEARPATH_ENABLE).value() == 1, "motor enabled"
        FakePin.levels[pins.CLEARPATH_HLFB] = config.HLFB_ASSERTED_LEVEL   # homed
        for _ in range(40):
            app.tick()
            timebase.sleep_ms(config.LOOP_PERIOD_MS)
        assert app.fixture.state == "setup"
        main.safe_shutdown(app)
        assert pin(pins.RELAY_BOX_CONTROL).value() == 0 and pin(pins.CLEARPATH_ENABLE).value() == 0


def test_maintenance_mode_when_go_held_at_power_on():
    fresh()
    import main
    with RealConfig():
        assert not main.maintenance_mode_requested()
        FakePin.levels[pins.GO_BUTTON] = 0
        assert main.maintenance_mode_requested()


# ---------------------------------------------------------------------
TESTS = [
    test_every_power_output_starts_low_and_cs_high,
    test_solenoid_pulse_and_hard_limit_on_real_pins,
    test_clearpath_pins_and_hlfb_polarity,
    test_inputs_polarity_and_selectors,
    test_beams_polarity,
    test_mic_interrupt_latches_a_short_bang,
    test_mic_analog_burst_catches_a_peak,
    test_display_start_up_commands,
    test_fill_rect_window_and_pixel_bytes,
    test_text_block_size_and_colors,
    test_text_is_clipped_at_the_screen_edge,
    test_touch_pressure_and_median,
    test_spi_speed_switches_between_display_and_touch,
    test_passive_buzzer_uses_pwm,
    test_whole_program_starts_on_a_fake_pico,
    test_maintenance_mode_when_go_held_at_power_on,
]


def run_all():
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
        from tests import fsutil
        fsutil.remove_tree(LOGS)
        for p in (TOUCH_CAL, COUNT, COUNT + ".tmp"):
            try:
                os.remove(p)
            except OSError:
                pass
    print("\n{}/{} passed".format(passed, len(TESTS)))
    return passed == len(TESTS)


if __name__ == "__main__":
    run_all()
