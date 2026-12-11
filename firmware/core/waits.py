"""
core/waits.py - waiting without blocking.

Sequences are written as generators: each `yield` hands control back to
the main loop for one pass (so Stop and E-stop are checked every
LOOP_PERIOD_MS), then the sequence carries on where it left off.

`guard` is an optional function called on every pass; it raises a
CycleFault if something it watches goes wrong (e.g. a hub slipping out).
"""

from util import timebase
from core.faults import CycleFault


def wait(seconds, guard=None):
    """Wait `seconds`."""
    start = timebase.now_ms()
    duration = timebase.ms(seconds)
    while timebase.elapsed_ms(start) < duration:
        if guard:
            guard()
        yield


def wait_until(condition, timeout_s, fault_code, guard=None):
    """Wait until condition() is True; raise CycleFault(fault_code) on timeout."""
    start = timebase.now_ms()
    timeout = timebase.ms(timeout_s)
    while not condition():
        if timebase.elapsed_ms(start) >= timeout:
            raise CycleFault(fault_code)
        if guard:
            guard()
        yield
