"""
drivers/pico/buzzer.py - the buzzer MOSFET gate.

"active" buzzers (PK-26N04W-03VQ) make their own tone: pin on/off.
"passive" buzzers (Adafruit 1739) need a tone: PWM at BUZZER_PWM_HZ,
50% duty while sounding.
"""

from machine import PWM, Pin

from drivers.buzzer import BuzzerBase


class PicoBuzzer(BuzzerBase):
    def __init__(self, pin_number, kind, pwm_hz):
        self._pin = Pin(pin_number, Pin.OUT, value=0)
        self._pwm = None
        if kind == "passive":
            self._pwm = PWM(self._pin)
            self._pwm.freq(pwm_hz)
            self._pwm.duty_u16(0)
        elif kind != "active":
            raise ValueError("BUZZER_TYPE must be 'active' or 'passive'")
        super().__init__()

    def _write(self, on):
        if self._pwm:
            self._pwm.duty_u16(32768 if on else 0)
        else:
            self._pin.value(1 if on else 0)
