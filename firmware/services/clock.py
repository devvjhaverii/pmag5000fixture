"""
services/clock.py - timestamps for the log.

On the Pico the clock is set from the internet (ntptime) once WiFi is up;
until then, times are written as time since power-on ("uptime+123.4s").
All times are UTC; phones show ntfy alerts in local time by themselves.
In simulation the clock starts at SIM_START (below) and follows the
simulated time.
"""

import time

from util import datefmt, timebase

SIM_START = 1793836800      # 2026-11-05T00:00:00Z, so simulated logs look real


class Clock:
    def __init__(self, net, simulated, retry_s):
        self._net = net
        self._simulated = simulated
        self._retry_ms = timebase.ms(retry_s)
        self._synced = simulated
        self._last_try = None

    def is_synced(self):
        return self._synced

    def update(self, network_allowed):
        """Try to set the clock (blocking) only when network_allowed."""
        if self._synced or not network_allowed or not self._net.is_connected():
            return
        if self._last_try is not None and timebase.elapsed_ms(self._last_try) < self._retry_ms:
            return
        self._last_try = timebase.now_ms()
        self._synced = self._net.sync_time()

    def now_iso(self):
        if self._simulated:
            return datefmt.iso_from_unix(SIM_START + timebase.now_ms() // 1000)
        if self._synced:
            return datefmt.iso_from_tuple(time.gmtime())
        return "uptime+{:.1f}s".format(timebase.now_ms() / 1000)
