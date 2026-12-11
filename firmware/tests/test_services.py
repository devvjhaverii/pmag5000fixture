"""
tests/test_services.py - checks logging, the clock and ntfy alerts.

Laptop:  python3 -m tests.test_services
Pico:    import tests.test_services as t; t.run_all()
"""

import os

import config
import main
from core import state_machine as sm
from services.clock import Clock
from services.logger import CycleLogger
from services.notifier import Notifier
from tests import fsutil
from util import timebase

LOG_DIR = "test_svc_logs"
COUNT_PATH = "test_svc_count.json"
_app = None


# ---------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------
def clean():
    fsutil.remove_tree(LOG_DIR)
    for p in (COUNT_PATH, COUNT_PATH + ".tmp"):
        try:
            os.remove(p)
        except OSError:
            pass


def build(faults=None, events=None, selector="left", keep_files=False):
    global _app
    if not keep_files:
        clean()
    scenario = [(0.0, "selector", selector)] + (events or [])
    _app = main.App(faults=faults, scenario=scenario, counter_path=COUNT_PATH, log_dir=LOG_DIR)
    return _app


def run_until(condition, max_s):
    end = timebase.now_ms() + timebase.ms(max_s)
    while timebase.now_ms() < end:
        _app.tick()
        if condition():
            return True
        timebase.sleep_ms(config.LOOP_PERIOD_MS)
    return False


def start_run(app):
    app.hw.world.load_scenario([(1.0, "go", None), (7.0, "go", None)])
    assert run_until(lambda: app.fixture.state == sm.RUNNING, 20)


def results(path):
    return [r[3] for r in fsutil.read_rows(path)[1:]]


def titles(app):
    return [a["headers"]["Title"] for a in app.hw.world.sent_alerts]


# ---------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------
def test_log_of_a_clean_run():
    app = build(selector="center")
    start_run(app)
    assert run_until(lambda: app.fixture.counter.count == 3, 60)
    app.fixture.choose  # noqa - run continues; check the file mid-run
    rows = fsutil.read_rows(LOG_DIR + "/run_0001.csv")
    assert rows[0] == ["run", "cycle", "time_utc", "result", "detail"]
    assert [r[3] for r in rows[1:]] == ["RUN_START", "PASS", "PASS", "PASS"]
    assert rows[2][1] == "1" and rows[4][1] == "3"
    assert rows[1][4] == "target=100 side=front"
    times = [r[2] for r in rows[1:]]
    assert all(t.endswith("Z") and t.startswith("2026-") for t in times)
    assert times == sorted(times), "timestamps in order"


def test_log_records_faults_and_interruptions_with_step():
    app = build(faults={"no_bang": 2}, selector="center",
                events=[(0.0, "choose", "retract"), (0.0, "choose", "resume")])
    start_run(app)
    assert run_until(lambda: app.fixture.counter.count == 3, 120)
    rows = fsutil.read_rows(LOG_DIR + "/run_0001.csv")[1:]
    assert [r[3] for r in rows] == ["RUN_START", "PASS", "FAIL", "RESUMED", "PASS", "PASS"]
    fail = rows[2]
    assert fail[1] == "2" and fail[4].startswith("no_bang:") and "step=10" in fail[4]


def test_log_marks_stop_before_fire():
    app = build(events=[(12.0, "stop", True)])
    start_run(app)
    assert run_until(lambda: app.fixture.state == sm.PAUSED, 30)
    row = fsutil.read_rows(LOG_DIR + "/run_0001.csv")[-1]
    assert row[3] == "STOPPED" and row[4].startswith("step=")
    assert int(row[4][5:]) < 10, "stopped before the shot"


def test_new_log_file_per_run():
    app = build()
    start_run(app)
    assert run_until(lambda: app.fixture.state == sm.COMPLETE, 60)
    app.fixture.choose("done")
    app.hw.world.load_scenario([(0.5, "go", None)])
    assert run_until(lambda: app.fixture.state == sm.COMPLETE, 60)
    assert sorted(os.listdir(LOG_DIR)) == ["run_0001.csv", "run_0002.csv"]
    assert results(LOG_DIR + "/run_0001.csv")[-1] == "RUN_COMPLETE"
    assert results(LOG_DIR + "/run_0002.csv") == ["RUN_START", "PASS", "RUN_COMPLETE"]


def test_exact_count_recovered_after_power_loss():
    app = build(selector="center")
    start_run(app)
    assert run_until(lambda: app.fixture.counter.count == 25, 600)
    # Power cut: nothing gets a chance to save. The count file says 20
    # (saved every 10), but the log has all 25 cycles.
    app2 = build(keep_files=True, events=[(1.0, "go", None)])
    assert run_until(lambda: app2.fixture.state == sm.PAUSED, 20)
    assert app2.fixture.fault == "power_loss"
    assert app2.counter.count == 25, "count restored from the log, got {}".format(app2.counter.count)
    app2.fixture.choose("resume")
    assert run_until(lambda: app2.counter.count == 26, 60)
    assert results(LOG_DIR + "/run_0001.csv").count("PASS") == 26, "same log file continued"


def test_oldest_logs_deleted_when_flash_is_low():
    clean()
    clock = Clock(None, simulated=True, retry_s=60)
    log = CycleLogger(LOG_DIR, clock, 1, min_free_kb=256)
    for n in (1, 2, 3):
        log.on_event("run_started", {"target": 1, "fire_side": "front"})
        log.on_event("run_complete", {"count": 1})
    free = [100 * 1024, 100 * 1024, 900 * 1024]     # low, low, then enough
    log.free_bytes = lambda: free[0] if len(free) == 1 else free.pop(0)
    log.on_event("run_started", {"target": 1, "fire_side": "front"})
    assert log.deleted == ["run_0001.csv", "run_0002.csv"]
    assert sorted(os.listdir(LOG_DIR)) == ["run_0003.csv", "run_0004.csv"]


# ---------------------------------------------------------------------
# Alerts
# ---------------------------------------------------------------------
def test_alert_on_fault_with_details():
    app = build(faults={"hub1_no_latch": 1})
    start_run(app)
    assert run_until(lambda: app.hw.world.sent_alerts, 60)
    a = app.hw.world.sent_alerts[0]
    assert a["url"] == config.NTFY_SERVER + "/simulated-topic"
    assert a["headers"]["Title"] == "ProMag fixture: FAULT at cycle 1 of 1"
    assert a["headers"]["Priority"] == "high"
    assert "Hub 1 not detected" in a["body"] and "paused" in a["body"]


def test_no_alert_on_stop():
    app = build(events=[(12.0, "stop", True)])
    start_run(app)
    assert run_until(lambda: app.fixture.state == sm.PAUSED, 30)
    run_until(lambda: False, 5)
    assert app.hw.world.sent_alerts == []


def test_alerts_on_estop_complete_and_abort():
    app = build(events=[(12.0, "estop", True), (14.0, "estop", False),
                        (0.0, "choose", "confirm"), (0.0, "choose", "resume")])
    start_run(app)
    assert run_until(lambda: app.fixture.state == sm.COMPLETE, 90)
    run_until(lambda: False, 1)
    t = titles(app)
    assert t == ["ProMag fixture: E-STOP pressed", "ProMag fixture: Run complete"], t
    assert app.hw.world.sent_alerts[0]["headers"]["Priority"] == "urgent"
    app.fixture.choose("done")
    app2 = build(faults={"no_fire": 1}, selector="center",
                 events=[(0.0, "choose", "retract"), (0.0, "choose", "abort")])
    start_run(app2)
    assert run_until(lambda: len(app2.hw.world.sent_alerts) == 2, 90)
    assert titles(app2)[1] == "ProMag fixture: Run aborted"


def test_alert_waits_for_wifi_then_sends():
    app = build(faults={"no_bang": 1},
                events=[(0.0, "wifi", False), (200.0, "wifi", True)])
    start_run(app)
    assert run_until(lambda: app.fixture.state == sm.PAUSED, 60)
    run_until(lambda: False, 30)
    assert app.hw.world.sent_alerts == [] and len(app.notifier.queue) == 1
    assert run_until(lambda: app.hw.world.sent_alerts, 300)
    assert app.notifier.queue == []


def test_failed_send_is_retried_after_delay():
    app = build(faults={"no_bang": 1}, events=[(0.0, "ntfy_up", False)])
    start_run(app)
    assert run_until(lambda: app.hw.world.post_attempts == 1, 60)
    first = timebase.now_ms()
    app.hw.world.ntfy_up = True
    assert run_until(lambda: app.hw.world.sent_alerts, 120)
    waited = timebase.now_ms() - first
    assert waited >= timebase.ms(config.ALERT_RETRY_S) - 50, "retried too soon"


def test_never_sends_while_a_cycle_runs():
    app = build(faults={"no_bang": 2}, selector="center",
                events=[(0.0, "ntfy_up", False), (0.0, "choose", "retract"),
                        (0.0, "choose", "resume")])
    states = []
    app.hw.net.on_post = lambda url, body, headers: states.append(app.fixture.state)
    start_run(app)
    app.hw.world.load_scenario([(200.0, "ntfy_up", True)])
    assert run_until(lambda: app.hw.world.sent_alerts, 1200)
    assert states and sm.RUNNING not in states, states


def test_alerts_off_without_a_topic():
    clean()
    n = Notifier(net=None, counter=None, server="https://ntfy.sh", topic=None,
                 fixture_name="X", retry_s=60, queue_max=5)
    n.on_event("fault", {"text": "x", "cycle": 1, "code": "no_bang"})
    n.update(True)
    assert not n.enabled() and n.queue == []


def test_queue_drops_oldest_beyond_max():
    from core.counter import Counter
    c = Counter(COUNT_PATH, 10)
    c.target = 5
    n = Notifier(net=None, counter=c, server="https://ntfy.sh", topic="t",
                 fixture_name="X", retry_s=60, queue_max=3)
    for i in range(5):
        n.on_event("run_aborted", {"count": i})
    assert len(n.queue) == 3 and n.dropped == 2


# ---------------------------------------------------------------------
# Runner
# ---------------------------------------------------------------------
TESTS = [
    test_log_of_a_clean_run,
    test_log_records_faults_and_interruptions_with_step,
    test_log_marks_stop_before_fire,
    test_new_log_file_per_run,
    test_exact_count_recovered_after_power_loss,
    test_oldest_logs_deleted_when_flash_is_low,
    test_alert_on_fault_with_details,
    test_no_alert_on_stop,
    test_alerts_on_estop_complete_and_abort,
    test_alert_waits_for_wifi_then_sends,
    test_failed_send_is_retried_after_delay,
    test_never_sends_while_a_cycle_runs,
    test_alerts_off_without_a_topic,
    test_queue_drops_oldest_beyond_max,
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
        clean()
    print("\n{}/{} passed".format(passed, len(TESTS)))
    return passed == len(TESTS)


if __name__ == "__main__":
    run_all()
