"""
tools/bringup/mic.py - tunes bang detection. Measures the quiet room, then
a real shot (or a sharp clap to start), and suggests settings.
"""

import config
import pins
from machine import ADC, Pin
from tools.bringup.common import banner, note, wait_enter
from util import timebase


def _listen(adc, pin, seconds, baseline):
    """(largest deviation from baseline, digital edges) over `seconds`."""
    edges = [0]

    def on_edge(p):
        edges[0] += 1
    trigger = Pin.IRQ_RISING if config.MIC_DIGITAL_ACTIVE_LEVEL else Pin.IRQ_FALLING
    pin.irq(trigger=trigger, handler=on_edge)
    peak = 0
    end = timebase.now_ms() + timebase.ms(seconds)
    while timebase.elapsed_ms(end) < 0:
        d = abs(adc.read_u16() - baseline)
        if d > peak:
            peak = d
    pin.irq(handler=None)
    return peak, edges[0]


def run():
    banner("Microphone")
    adc = ADC(pins.MIC_ANALOG)
    pin = Pin(pins.MIC_DIGITAL, Pin.IN)
    wait_enter("Keep the room as during a test (fixture idle) for 5 s")
    baseline = sum(adc.read_u16() for _ in range(200)) // 200
    quiet_peak, quiet_edges = _listen(adc, pin, 5, baseline)
    print("  quiet: baseline {}, largest deviation {}, digital triggers {}".format(
        baseline, quiet_peak, quiet_edges))
    wait_enter("Now make the bang within 10 s (fire the ProMag, or clap sharply)")
    bang_peak, bang_edges = _listen(adc, pin, 10, baseline)
    print("  bang:  largest deviation {}, digital triggers {}".format(bang_peak, bang_edges))
    print("")
    if bang_edges and not quiet_edges:
        print("Digital output works: triggers on the bang, not in the quiet room.")
        note("MIC_MODE", '"digital"', "recommended")
    elif quiet_edges:
        print("Digital output triggers in the quiet room: turn the module's trimmer to")
        print("raise its threshold and repeat, or use analog mode.")
    else:
        print("Digital output never triggered: turn the trimmer the other way and repeat.")
    if bang_peak > quiet_peak * 2:
        note("MIC_ANALOG_THRESHOLD", (bang_peak + quiet_peak) // 2, "halfway between quiet and bang")
    else:
        print("Analog: the bang is not clearly louder than the room; check mic placement.")


if __name__ == "__main__":
    run()
