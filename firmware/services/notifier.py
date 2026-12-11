"""
services/notifier.py - push alerts to the study owner's phone via ntfy.

Sends on: fault, E-stop, run complete, run aborted. Not on Stop (the
operator is standing there). Alerts queue up and are retried every
ALERT_RETRY_S if WiFi or ntfy is down.

Sending blocks the Pico for a second or two, so update() is only allowed
to send while no test cycle is running. Alerts are created when the
fixture pauses or finishes, so they normally go out immediately.

Anyone subscribed to the topic in the free ntfy app gets the alerts.
The header names (Title, Priority, Tags) follow ntfy's documented
publishing API; verify against https://docs.ntfy.sh if alerts look wrong.
"""

from util import timebase


class Notifier:
    def __init__(self, net, counter, server, topic, fixture_name, retry_s, queue_max):
        self._net = net
        self._counter = counter
        self._url = None if not topic else server.rstrip("/") + "/" + topic
        self._name = fixture_name
        self._retry_ms = timebase.ms(retry_s)
        self._queue_max = queue_max
        self.queue = []             # alerts waiting to be sent
        self.sent = 0
        self.dropped = 0
        self._next_try_ms = timebase.now_ms()

    def enabled(self):
        return self._url is not None

    # ------------------------------------------------------------------
    def on_event(self, event, data):
        if not self.enabled():
            return
        c = self._counter
        progress = "{}/{}".format(c.count, c.target)
        if event == "fault":
            where = "cycle {} of {}".format(data["cycle"], c.target) if data.get("cycle") else "homing"
            self._add("FAULT at " + where,
                      "{}. {} cycles counted. The fixture is paused and waiting for an operator."
                      .format(data["text"], c.count), "high", "warning")
        elif event == "estop":
            body = "Motor and solenoid power cut."
            if data.get("cycle"):
                body = "At cycle {} of {} ({} counted). ".format(data["cycle"], c.target, c.count) + body
            self._add("E-STOP pressed", body, "urgent", "rotating_light")
        elif event == "run_complete":
            self._add("Run complete", "{} cycles completed.".format(progress),
                      "default", "white_check_mark")
        elif event == "run_aborted":
            self._add("Run aborted", "Aborted by the operator at {} counted cycles.".format(progress),
                      "default", "stop_sign")

    def update(self, network_allowed):
        """Send the oldest waiting alert, if allowed and due."""
        if not self.queue or not self.enabled() or not network_allowed:
            return
        if timebase.elapsed_ms(self._next_try_ms) < 0:
            return
        if not self._net.is_connected():
            self._next_try_ms = timebase.now_ms() + self._retry_ms
            return
        alert = self.queue[0]
        headers = {"Title": alert["title"], "Priority": alert["priority"], "Tags": alert["tags"]}
        if self._net.post(self._url, alert["body"], headers):
            self.queue.pop(0)
            self.sent += 1
            self._next_try_ms = timebase.now_ms()
        else:
            self._next_try_ms = timebase.now_ms() + self._retry_ms

    # ------------------------------------------------------------------
    def _add(self, what, body, priority, tags):
        self.queue.append({"title": "{}: {}".format(self._name, what), "body": body,
                           "priority": priority, "tags": tags})
        while len(self.queue) > self._queue_max:
            self.queue.pop(0)
            self.dropped += 1
