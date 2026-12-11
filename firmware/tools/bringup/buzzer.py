"""tools/bringup/buzzer.py - plays each alarm pattern."""

import config
import pins
from drivers.buzzer import PATTERNS
from drivers.pico.buzzer import PicoBuzzer
from tools.bringup.common import ask_yes, banner, wait_enter
from util import timebase


def run():
    banner("Buzzer ({})".format(config.BUZZER_TYPE))
    b = PicoBuzzer(pins.BUZZER, config.BUZZER_TYPE, config.BUZZER_PWM_HZ)
    for name in ("complete", "fault", "estop"):
        wait_enter("Play '{}' for 3 s?".format(name))
        b.play(name)
        end = timebase.now_ms() + 3000
        while timebase.elapsed_ms(end) < 0:
            b.update()
            timebase.sleep_ms(5)
        b.stop()
    if not ask_yes("Loud enough from where an operator would be?"):
        print("Mount it outside the enclosure, or choose a louder (95 dB+) buzzer.")


if __name__ == "__main__":
    run()
