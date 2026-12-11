"""
drivers/network.py - WiFi, sending web requests, and setting the clock.

update() and is_connected() never block. post() and sync_time() DO block
(for a second or two), so the services only call them when no test cycle
is running.
"""


class NetworkBase:
    def update(self):
        """Keep the WiFi connection alive (non-blocking). Call every pass."""

    def is_connected(self):
        raise NotImplementedError

    def post(self, url, body, headers):
        """Send an HTTP POST. Returns True on a 2xx reply. BLOCKS."""
        raise NotImplementedError

    def sync_time(self):
        """Set the clock from the internet. Returns True on success. BLOCKS."""
        raise NotImplementedError


class NullNetwork(NetworkBase):
    """Used when there is no fixture_secrets.py: never connected."""

    def is_connected(self):
        return False

    def post(self, url, body, headers):
        return False

    def sync_time(self):
        return False
