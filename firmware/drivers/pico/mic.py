"""
drivers/pico/mic.py - KY-037 microphone.

Digital mode: a bang is only a few milliseconds long, shorter than one
main-loop pass, so a pin interrupt LATCHES the comparator edge and the
next update() sees it even if the pin has already dropped back.

Analog mode: while listening, each update() takes a burst of ADC readings
(MIC_ANALOG_BURST) and keeps the one furthest from the baseline, so short
peaks are not missed between passes.
"""

from machine import ADC, Pin

from drivers.mic import MicBase


class PicoMic(MicBase):
    def __init__(self, digital_pin, analog_pin, digital_active_level, mode,
                 analog_threshold, analog_burst):
        super().__init__(mode, analog_threshold)
        self._pin = Pin(digital_pin, Pin.IN)
        self._level = digital_active_level
        self._adc = ADC(analog_pin)
        self._burst = max(1, analog_burst)
        self._edge = False
        trigger = Pin.IRQ_RISING if digital_active_level else Pin.IRQ_FALLING
        self._pin.irq(trigger=trigger, handler=self._on_edge)

    def _on_edge(self, pin):
        self._edge = True

    def arm(self):
        self._edge = False
        super().arm()

    def _measure_baseline(self):
        """Average of a burst of plain readings: a steadier quiet level."""
        total = 0
        for _ in range(self._burst):
            total += self._adc.read_u16()
        return total // self._burst

    def _read_digital_active(self):
        hit = self._edge or self._pin.value() == self._level
        self._edge = False
        return hit

    def _read_analog(self):
        best = self._adc.read_u16()
        if not self._armed:
            return best
        dev = abs(best - self._baseline)
        for _ in range(self._burst - 1):
            v = self._adc.read_u16()
            d = abs(v - self._baseline)
            if d > dev:
                best, dev = v, d
        return best
