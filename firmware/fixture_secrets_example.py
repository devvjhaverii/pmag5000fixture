"""
fixture_secrets_example.py - TEMPLATE for private settings.

Copy this file to `fixture_secrets.py` and fill in real values. Never share
or commit `fixture_secrets.py`: it holds the WiFi password, and anyone who
knows the ntfy topic can read the fixture's alerts.

(Named fixture_secrets, not secrets, because Python already has a built-in
module called `secrets`.)

To cut off a previous study owner, change NTFY_TOPIC and give the new
name only to the current owner.
"""

WIFI_SSID = "your-network-name"
WIFI_PASSWORD = "your-network-password"

# Use a long random string, e.g. "promag-fixture-7f3k29xq8w1m".
NTFY_TOPIC = "replace-with-a-long-random-topic-name"
