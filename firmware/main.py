"""
main.py - starts the fixture. On the Pico this runs automatically at boot.

Each loop pass:
    hardware.update()            read inputs, end solenoid pulses, keep WiFi up
    fixture.update()             the state machine and the test cycle
    clock / notifier.update()    network work, only when no cycle is running
    ui.update()                  taps and screen

The screen (ui/) reads fixture.status() and passes taps to fixture.choose().
The logger and notifier listen to the fixture's events. The core never
calls them directly.
"""

import config
from hardware import build_hardware
from core.counter import Counter
from core.state_machine import Fixture, RUNNING
from services.clock import Clock
from services.logger import CycleLogger
from services.notifier import Notifier
from ui.app import UI
from util import timebase


def load_secrets():
    """fixture_secrets.py (WiFi + ntfy topic), or None if it is missing."""
    try:
        import fixture_secrets
        return fixture_secrets
    except ImportError:
        return None


class App:
    """Everything that runs the fixture, wired together."""

    def __init__(self, faults=None, scenario=None, counter_path=None, log_dir=None,
                 ntfy_topic=None):
        secrets = load_secrets()
        self.hw = build_hardware(config, secrets=secrets, faults=faults, scenario=scenario)
        self.counter = Counter(counter_path or config.COUNT_FILE, config.COUNT_SAVE_EVERY_N)
        self.fixture = Fixture(self.hw, config, self.counter)

        self.clock = Clock(self.hw.net, simulated=config.SIMULATION, retry_s=config.CLOCK_RETRY_S)
        self.logger = CycleLogger(log_dir or config.LOG_DIR, self.clock,
                                  config.LOG_FLUSH_EVERY_N, config.LOG_MIN_FREE_KB)
        topic = ntfy_topic or (secrets.NTFY_TOPIC if secrets else None)
        if topic is None and config.SIMULATION:
            topic = "simulated-topic"
        self.notifier = Notifier(self.hw.net, self.counter, config.NTFY_SERVER, topic,
                                 config.FIXTURE_NAME, config.ALERT_RETRY_S,
                                 config.ALERT_QUEUE_MAX)
        if not self.notifier.enabled():
            print("WARNING: no fixture_secrets.py with NTFY_TOPIC - alerts are OFF")

        self.fixture.add_listener(self.logger.on_event)
        self.fixture.add_listener(self.notifier.on_event)
        self.logger.recover_count(self.counter)     # exact count after a power loss

        self.ui = UI(self.hw, self.fixture, config)

    def tick(self):
        """One pass of the main loop."""
        self.hw.update()
        if self.hw.world is not None:
            self._apply_sim_choices()
        self.fixture.update()
        network_allowed = self.fixture.state != RUNNING   # sending blocks; never mid-cycle
        self.clock.update(network_allowed)
        self.notifier.update(network_allowed)
        self.ui.wifi = self.hw.net.is_connected()
        self.ui.update()

    def _apply_sim_choices(self):
        """Simulation only: scenario "choose" entries act like menu taps,
        applied in order, each once the menu offers it."""
        queue = self.hw.world.choice_queue
        fx = self.fixture
        while queue and queue[0] in fx.options and not fx.is_busy():
            if not fx.choose(queue[0]):
                break                   # refused for now (e.g. Stop held); retry next pass
            queue.pop(0)


def safe_shutdown(app):
    """Everything that moves off: used when the program stops for any reason."""
    try:
        app.hw.solenoids.all_off()
        app.hw.motor.disable()
        app.hw.power.off()
        app.hw.buzzer.stop()
        if app.counter.active:
            app.counter.save()
        app.logger.flush()
    except Exception:
        pass


def maintenance_mode_requested():
    """Real hardware: GO held during power-on skips the program (and the
    watchdog), leaving the Pico at its prompt for bring-up and file copies."""
    if config.SIMULATION:
        return False
    import pins
    from machine import Pin
    return Pin(pins.GO_BUTTON, Pin.IN).value() == config.GO_ACTIVE_LEVEL


def _write_crash_report(exc):
    try:
        import sys
        with open("crash.txt", "w") as f:
            if hasattr(sys, "print_exception"):        # MicroPython
                sys.print_exception(exc, f)
            else:
                import traceback
                traceback.print_exception(type(exc), exc, exc.__traceback__, file=f)
    except Exception:
        pass


def run_forever():
    if maintenance_mode_requested():
        print("Maintenance mode (GO held at power-on): fixture program not started.")
        return
    app = App()
    wdt = None
    if not config.SIMULATION and config.WATCHDOG_ENABLED:
        from machine import WDT
        wdt = WDT(timeout=min(config.WATCHDOG_MS, 8300))
    try:
        while True:
            app.tick()
            if wdt:
                wdt.feed()
            timebase.sleep_ms(config.LOOP_PERIOD_MS)
    except KeyboardInterrupt:
        safe_shutdown(app)
        print("Stopped. Outputs off. (With the watchdog on, the Pico resets in a few"
              " seconds; hold GO at power-on for maintenance mode.)")
    except Exception as e:
        # Unexpected error: make everything safe, record why, and let the
        # watchdog (or a re-raise) restart the Pico. The run is resumable.
        safe_shutdown(app)
        _write_crash_report(e)
        raise


if __name__ == "__main__":
    run_forever()
