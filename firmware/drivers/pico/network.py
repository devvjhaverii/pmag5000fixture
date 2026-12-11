"""
drivers/pico/network.py - WiFi and web requests on the real Pico 2W.

NOT YET TESTED ON HARDWARE (written before the parts arrived). It uses the
standard MicroPython modules `network`, `requests` (older firmware calls
it `urequests`) and `ntptime`; verify against the MicroPython docs for
the firmware version you flash.

Note: MicroPython's HTTPS does not check the server's certificate by
default. That is acceptable for sending alert text to ntfy, but do not
send anything secret this way.
"""

import network

from drivers.network import NetworkBase
from util import timebase

try:
    import requests
except ImportError:
    import urequests as requests


class PicoNetwork(NetworkBase):
    def __init__(self, ssid, password, retry_s):
        self._ssid = ssid
        self._password = password
        self._retry_ms = timebase.ms(retry_s)
        self._wlan = network.WLAN(network.STA_IF)
        self._wlan.active(True)
        self._last_try = None
        self._try_connect()

    def _try_connect(self):
        self._last_try = timebase.now_ms()
        try:
            self._wlan.connect(self._ssid, self._password)
        except OSError:
            pass                    # e.g. already connecting; try again later

    def update(self):
        if not self._wlan.isconnected() and timebase.elapsed_ms(self._last_try) >= self._retry_ms:
            self._try_connect()

    def is_connected(self):
        return self._wlan.isconnected()

    def post(self, url, body, headers):
        try:
            r = requests.post(url, data=body.encode("utf-8"), headers=headers)
            ok = 200 <= r.status_code < 300
            r.close()
            return ok
        except Exception:
            return False

    def sync_time(self):
        try:
            import ntptime
            ntptime.settime()       # sets the Pico's clock to UTC
            return True
        except Exception:
            return False
