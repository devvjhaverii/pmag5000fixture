"""
sim/network.py - simulated WiFi and ntfy. Scenario actions "wifi" and
"ntfy_up" (True/False) take them down and up. Every alert that "reaches"
ntfy is kept in world.sent_alerts for tests to check.
"""

from drivers.network import NetworkBase
from util import timebase


class SimNetwork(NetworkBase):
    def __init__(self, world):
        self._world = world
        self.on_post = None          # tests can hook in here

    def is_connected(self):
        self._world.update()
        return self._world.wifi_up

    def post(self, url, body, headers):
        w = self._world
        w.update()
        w.post_attempts += 1
        if self.on_post:
            self.on_post(url, body, headers)
        if not (w.wifi_up and w.ntfy_up):
            return False
        w.sent_alerts.append({"url": url, "body": body, "headers": dict(headers),
                              "time_ms": timebase.now_ms()})
        w.log("ntfy: " + headers.get("Title", ""))
        return True

    def sync_time(self):
        return self._world.wifi_up
