"""
drivers/mic.py - bang detection with the KY-037 microphone.

Use: arm() just before firing, then check heard() inside the bang window.
The mic only listens while armed, so the buzzer and lab noise outside the
firing window can never count as a shot.

Two modes (config MIC_MODE):
  "digital" - the module's comparator output; threshold set by its trimmer.
  "analog"  - ADC reading compared with a baseline taken at arm().
"""

from util import timebase


class MicBase:
    def __init__(self, mode, analog_threshold):
        if mode not in ("digital", "analog"):
            raise ValueError("MIC_MODE must be 'digital' or 'analog'")
        self._mode = mode
        self._threshold = analog_threshold
        self._armed = False
        self._heard_ms = None
        self._baseline = 0

    # ---- subclass hooks -------------------------------------------------
    def _read_digital_active(self):
        raise NotImplementedError

    def _read_analog(self):
        """Raw ADC reading, 0-65535."""
        raise NotImplementedError

    # ---- public API -----------------------------------------------------
    def _measure_baseline(self):
        """Quiet level for analog mode, taken when listening starts."""
        return self._read_analog()

    def arm(self):
        self._heard_ms = None
        if self._mode == "analog":
            self._baseline = self._measure_baseline()
        self._armed = True

    def disarm(self):
        self._armed = False

    def update(self):
        if not self._armed or self._heard_ms is not None:
            return
        if self._detect():
            self._heard_ms = timebase.now_ms()

    def heard(self):
        return self._heard_ms is not None

    def heard_at_ms(self):
        return self._heard_ms

    def _detect(self):
        if self._mode == "digital":
            return self._read_digital_active()
        return abs(self._read_analog() - self._baseline) >= self._threshold
