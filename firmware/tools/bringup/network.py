"""
tools/bringup/network.py - WiFi, internet clock and a test ntfy alert.
Needs fixture_secrets.py. Subscribe to the topic in the ntfy app first.
"""

import config
from services.clock import Clock
from tools.bringup.common import ask_yes, banner
from util import timebase


def run():
    banner("WiFi + ntfy")
    try:
        import fixture_secrets as s
    except ImportError:
        print("No fixture_secrets.py: copy fixture_secrets_example.py and fill it in.")
        return
    from drivers.pico.network import PicoNetwork
    net = PicoNetwork(s.WIFI_SSID, s.WIFI_PASSWORD, config.WIFI_RETRY_S)
    print("Connecting to '{}' (up to 30 s)...".format(s.WIFI_SSID))
    end = timebase.now_ms() + 30000
    while not net.is_connected() and timebase.elapsed_ms(end) < 0:
        net.update()
        timebase.sleep_ms(200)
    if not net.is_connected():
        print("Not connected. Check the name/password; corporate networks may need IT")
        print("(enterprise logins are probably not supported; ask for a device network).")
        return
    print("Connected.")
    clock = Clock(net, simulated=False, retry_s=0)
    clock.update(True)
    print("Clock:", clock.now_iso(), "(synced)" if clock.is_synced() else "(NOT synced: NTP blocked?)")
    url = config.NTFY_SERVER.rstrip("/") + "/" + s.NTFY_TOPIC
    ok = net.post(url, "Bring-up test from the ProMag fixture.",
                  {"Title": config.FIXTURE_NAME + ": test alert", "Priority": "default",
                   "Tags": "test_tube"})
    print("ntfy server replied:", "OK" if ok else "FAILED (blocked by the network?)")
    if ok:
        ask_yes("Did the phone(s) subscribed to the topic get the test alert?")


if __name__ == "__main__":
    run()
