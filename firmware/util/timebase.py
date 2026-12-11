"""
util/timebase.py - millisecond time helpers for the Pico and a laptop.

Every module asks this file for the time instead of calling `time`
directly. That gives two benefits:
  * The same code runs on the Pico (MicroPython) and a laptop (CPython).
  * In simulation the clock can be VIRTUAL: sleep_ms() just moves the
    clock forward, so a 5,000-cycle run finishes in seconds.
"""

import time

try:
    # MicroPython (Pico)
    _hw_ticks_ms = time.ticks_ms
    _hw_ticks_diff = time.ticks_diff
    _hw_sleep_ms = time.sleep_ms
    ON_PICO = True
except AttributeError:
    # CPython (laptop)
    ON_PICO = False
    _t0 = time.monotonic()

    def _hw_ticks_ms():
        return int((time.monotonic() - _t0) * 1000)

    def _hw_ticks_diff(a, b):
        return a - b

    def _hw_sleep_ms(ms):
        time.sleep(ms / 1000)


_virtual = False
_virtual_now = 0


def use_virtual_clock(start_ms=0):
    """Switch to the simulated clock (simulation only). Resets it to start_ms."""
    global _virtual, _virtual_now
    _virtual = True
    _virtual_now = start_ms


def is_virtual():
    return _virtual


def now_ms():
    """Current time in milliseconds (only differences are meaningful)."""
    return _virtual_now if _virtual else _hw_ticks_ms()


def elapsed_ms(start_ms):
    """Milliseconds since start_ms. Safe across the Pico's counter wraparound."""
    if _virtual:
        return _virtual_now - start_ms
    return _hw_ticks_diff(_hw_ticks_ms(), start_ms)


def diff_ms(later_ms, earlier_ms):
    """later_ms - earlier_ms, safe across the Pico's counter wraparound."""
    if _virtual:
        return later_ms - earlier_ms
    return _hw_ticks_diff(later_ms, earlier_ms)


def sleep_ms(ms):
    """Wait. On the virtual clock this returns instantly and moves time forward."""
    global _virtual_now
    if _virtual:
        _virtual_now += int(ms)
    else:
        _hw_sleep_ms(int(ms))


def ms(seconds):
    """Convert seconds (as written in config.py) to whole milliseconds."""
    return int(seconds * 1000)
