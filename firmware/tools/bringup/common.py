"""
tools/bringup/common.py - shared helpers for the bring-up scripts.

Run any script on the Pico (in maintenance mode: hold GO at power-on, or
before main.py is installed), e.g. at the prompt:
    from tools.bringup import solenoids; solenoids.run()
or open the file in Thonny and press Run. The watchdog is never started
by these scripts.
"""

import config
from util import timebase


def banner(title):
    print("")
    print("=" * 60)
    print(title)
    print("=" * 60)


def wait_enter(message):
    input(message + "  [Enter] ")


def ask_yes(question):
    """True unless the answer starts with n."""
    return not input(question + "  [Enter = yes, n = no] ").strip().lower().startswith("n")


def watch(read, seconds, period_ms=50, show_every_ms=None):
    """Call read() every period_ms for `seconds`; print its text whenever it
    changes (or every show_every_ms). Ctrl-C ends early."""
    last = None
    last_shown = timebase.now_ms()
    end = timebase.now_ms() + timebase.ms(seconds)
    try:
        while timebase.elapsed_ms(end) < 0:
            text = read()
            due = show_every_ms is not None and timebase.elapsed_ms(last_shown) >= show_every_ms
            if text != last or due:
                print(text)
                last = text
                last_shown = timebase.now_ms()
            timebase.sleep_ms(period_ms)
    except KeyboardInterrupt:
        print("(stopped)")


def note(setting, value, why):
    print("  -> config.py: {} = {}   ({})".format(setting, value, why))


def level_name(value, active_level, active_word, idle_word):
    return active_word if value == active_level else idle_word


def power_up_fixture():
    """Relay box ON (IPC-5, motor and solenoid power). Returns the relay driver."""
    import pins
    from drivers.pico.power import PicoPowerRelay
    relay = PicoPowerRelay(pins.RELAY_BOX_CONTROL)
    relay.on()
    print("Relay box ON; waiting {} s for the IPC-5...".format(config.POWER_UP_S))
    timebase.sleep_ms(timebase.ms(config.POWER_UP_S))
    return relay
