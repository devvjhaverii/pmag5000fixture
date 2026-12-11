"""
tests/test_bringup_smoke.py - runs every bring-up script against the
stand-in hardware with scripted answers, so a typo or a wrong call is
caught before it reaches the bench. (It cannot judge the real parts.)

Laptop:  python3 -m tests.test_bringup_smoke
"""

from tests import fake_pico
fake_pico.install()

import config
import pins
from tests.fake_pico import FakeADC, FakePin, FakeSPI
from tools.bringup import common
from util import timebase


def setup(answers=""):
    fake_pico.reset()
    FakePin.levels = {pins.GO_BUTTON: 1, pins.STOP_BUTTON: 0, pins.ESTOP_SENSE: 0,
                      pins.CYCLE_SELECT_A: 1, pins.CYCLE_SELECT_B: 1, pins.FIRE_SELECT: 1,
                      pins.IR_BEAM_1: 0, pins.IR_BEAM_2: 0, pins.CLEARPATH_HLFB: 1,
                      pins.MIC_DIGITAL: 0}
    FakeSPI.dc_gpio = pins.LCD_DC
    timebase.use_virtual_clock()
    queue = list(answers)
    common.input = lambda prompt="": queue.pop(0) if queue else ""
    # Each ADC read takes 1 ms of simulated time, so sampling loops finish.
    real_read = FakeADC.read_u16

    def timed_read(self):
        timebase.sleep_ms(1)
        return real_read(self)
    FakeADC.read_u16 = timed_read
    return real_read


def finish(real_read):
    FakeADC.read_u16 = real_read


def check(name, fn):
    try:
        fn()
        print("PASS  " + name)
        return True
    except Exception as e:
        print("FAIL  {}: {} {}".format(name, type(e).__name__, e))
        return False


def run_pins_check():
    r = setup()
    from tools.bringup import pins_check
    pins_check.run(seconds=0.5)
    finish(r)


def run_relay_estop():
    r = setup()
    from tools.bringup import relay_estop
    # E-stop "pressed" right away so the wait loop ends
    FakePin.levels[pins.ESTOP_SENSE] = config.ESTOP_ACTIVE_LEVEL
    relay_estop.run()                                  # refuses: already pressed
    FakePin.levels[pins.ESTOP_SENSE] = 0
    common.input = _press_estop_on_third_prompt()
    relay_estop.run()
    assert FakePin.registry[pins.RELAY_BOX_CONTROL].value() == 0
    finish(r)


def _press_estop_on_third_prompt():
    count = [0]

    def answer(prompt=""):
        count[0] += 1
        if count[0] == 2:                              # after "relay ON" question
            FakePin.levels[pins.ESTOP_SENSE] = config.ESTOP_ACTIVE_LEVEL
        return ""
    return answer


def run_solenoids():
    r = setup()
    from tools.bringup import solenoids
    solenoids.run()
    for g in (pins.MAIN_SOLENOID_FRONT, pins.MAIN_SOLENOID_BACK,
              pins.SIDE_SOLENOID_SAFETY_ON, pins.SIDE_SOLENOID_SAFETY_OFF):
        assert 1 in FakePin.registry[g].history, "GP{} never fired".format(g)
        assert FakePin.registry[g].value() == 0
    assert FakePin.registry[pins.RELAY_BOX_CONTROL].value() == 0
    finish(r)


def run_clearpath():
    r = setup()
    from tools.bringup import clearpath
    from drivers.pico.clearpath import PicoClearPath
    real_enable = PicoClearPath.enable

    def enable(self):                                  # "homes" instantly
        real_enable(self)
        FakePin.levels[pins.CLEARPATH_HLFB] = config.HLFB_ASSERTED_LEVEL
    PicoClearPath.enable = enable
    try:
        clearpath.run()
    finally:
        PicoClearPath.enable = real_enable
    assert FakePin.registry[pins.CLEARPATH_ENABLE].value() == 0, "motor left enabled"
    finish(r)


def run_beams():
    r = setup()
    from tools.bringup import beams
    count = [0]

    def answer(prompt=""):
        count[0] += 1
        broken = count[0] % 2 == 0                     # 2nd/4th prompt: block it
        level = config.BEAM_BROKEN_LEVEL if broken else 1 - config.BEAM_BROKEN_LEVEL
        FakePin.levels[pins.IR_BEAM_1] = level
        FakePin.levels[pins.IR_BEAM_2] = level
        return ""
    common.input = answer
    beams.run()
    finish(r)


def run_mic():
    r = setup()
    from tools.bringup import mic
    FakeADC.readings[pins.MIC_ANALOG] = 32768
    mic.run()
    finish(r)


def run_display():
    r = setup()
    from tools.bringup import display
    display.run()
    assert len(FakeSPI.log) > 100
    finish(r)


def run_touch():
    r = setup()
    from tools.bringup import touch

    def respond(tx):
        v = 0 << 3
        return bytes((0, (v >> 8) & 0xFF, v & 0xFF))
    FakeSPI.responder = respond
    touch.run()
    finish(r)


def run_buzzer():
    r = setup()
    from tools.bringup import buzzer
    buzzer.run()
    assert 1 in FakePin.registry[pins.BUZZER].history
    finish(r)


def run_network():
    import sys
    from tests.fake_pico import FakeRequests
    r = setup()
    secrets = fake_pico._Module()
    secrets.WIFI_SSID, secrets.WIFI_PASSWORD, secrets.NTFY_TOPIC = "lab", "pw", "test-topic"
    sys.modules["fixture_secrets"] = secrets
    try:
        from tools.bringup import network
        network.run()
        assert FakeRequests.posts, "test alert was not sent"
        url, data, headers = FakeRequests.posts[0]
        assert url == config.NTFY_SERVER + "/test-topic" and headers["Title"].endswith("test alert")
    finally:
        del sys.modules["fixture_secrets"]
    finish(r)


SCRIPTS = [
    ("pins_check", run_pins_check), ("relay_estop", run_relay_estop),
    ("solenoids", run_solenoids), ("clearpath", run_clearpath), ("beams", run_beams),
    ("mic", run_mic), ("display", run_display), ("touch", run_touch),
    ("buzzer", run_buzzer), ("network", run_network),
]


def run_all():
    passed = sum(1 for name, fn in SCRIPTS if check(name, fn))
    print("\n{}/{} bring-up scripts ran cleanly".format(passed, len(SCRIPTS)))
    return passed == len(SCRIPTS)


if __name__ == "__main__":
    run_all()
