"""
drivers/inputs.py - Go, Stop, E-stop sense and the two selector switches.

A subclass reports whether each control is "active" (polarity already
applied). This base debounces them, turns the Go button into a one-shot
press event, and decodes the selectors.

Input names: go, stop, estop, sel_a, sel_b, fire_select
"""

from util.debounce import Debounced

INPUT_NAMES = ("go", "stop", "estop", "sel_a", "sel_b", "fire_select")


class InputsBase:
    def __init__(self, cycle_targets, fire_select_active_means, debounce_ms):
        self._targets = cycle_targets
        self._fire_active_means = fire_select_active_means
        self._debounce_ms = debounce_ms
        self._inputs = {}
        self._go_event = False

    # ---- subclass hook --------------------------------------------------
    def _read_active(self, name):
        raise NotImplementedError

    # ---- public API -----------------------------------------------------
    def _prime(self):
        """Subclasses call this at the end of __init__."""
        for name in INPUT_NAMES:
            self._inputs[name] = Debounced(self._read_active(name), self._debounce_ms)

    def update(self):
        for name in INPUT_NAMES:
            d = self._inputs[name]
            if d.feed(self._read_active(name)) and name == "go" and d.value:
                self._go_event = True

    def go_pressed(self):
        """True once per press of Go (the event is consumed)."""
        if self._go_event:
            self._go_event = False
            return True
        return False

    def clear_go(self):
        """Forget any Go press not yet consumed."""
        self._go_event = False

    def stop_active(self):
        return self._inputs["stop"].value

    def estop_active(self):
        return self._inputs["estop"].value

    def selector_position(self):
        """'left', 'center', 'right', or None if both contacts read closed
        (a wiring fault)."""
        a = self._inputs["sel_a"].value
        b = self._inputs["sel_b"].value
        if a and b:
            return None
        if a:
            return "left"
        if b:
            return "right"
        return "center"

    def cycle_target(self):
        """1, 100 or 5000 (from config), or None on a selector wiring fault."""
        pos = self.selector_position()
        return None if pos is None else self._targets[pos]

    def fire_side(self):
        """'front' or 'back'."""
        if self._inputs["fire_select"].value:
            return self._fire_active_means
        return "back" if self._fire_active_means == "front" else "front"
