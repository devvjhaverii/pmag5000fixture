"""
tools/run_sim.py - run the whole fixture program in simulation and print
what happens.

    python3 -m tools.run_sim                 # lists scenarios
    python3 -m tools.run_sim fault_retract_resume
"""

import sys

import config
import main
from sim.scenarios import SCENARIOS
from util import timebase

MAX_VIRTUAL_S = 4 * 3600


def run(name, verbose=True):
    faults, events = SCENARIOS[name]
    app = main.App(faults=faults, scenario=events, counter_path="sim_count.json", log_dir="sim_logs")
    hw, fixture = app.hw, app.fixture
    log = []

    def on_event(event, data):
        line = "[{:8.1f}s] EVENT {} {}".format(data["time_ms"] / 1000, event, _fmt(data))
        log.append(line)
        if verbose and event != "cycle_passed":
            print(line)

    fixture.add_listener(on_event)
    last_state = None
    idle_since = None
    while timebase.elapsed_ms(0) < MAX_VIRTUAL_S * 1000:
        app.tick()
        st = fixture.status()
        key = (st["state"], tuple(st["options"]))
        if key != last_state:
            last_state = key
            if verbose:
                print("[{:8.1f}s] state={} options={} {}".format(
                    timebase.now_ms() / 1000, st["state"], st["options"], st["message"]))
        idle = (hw.world.scenario_done() and not hw.world.choice_queue
                and st["state"] in ("complete", "setup") and not st["run_active"])
        if not idle:
            idle_since = None
        elif idle_since is None:
            idle_since = timebase.now_ms()
        elif timebase.elapsed_ms(idle_since) >= 1000:     # idle for 1 s: finished
            break
        timebase.sleep_ms(config.LOOP_PERIOD_MS)

    st = fixture.status()
    if verbose:
        print("Finished: state={} count={} shots fired={}".format(
            st["state"], fixture.counter.count, hw.world.shots_fired))
    return app, log


def _fmt(data):
    return " ".join("{}={}".format(k, data[k]) for k in sorted(data) if k != "time_ms")


if __name__ == "__main__":
    import os
    if len(sys.argv) < 2 or sys.argv[1] not in SCENARIOS:
        print("Scenarios: " + ", ".join(sorted(SCENARIOS)))
    else:
        run(sys.argv[1])
    try:
        os.remove("sim_count.json")
    except OSError:
        pass
