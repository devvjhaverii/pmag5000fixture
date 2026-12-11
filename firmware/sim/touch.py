"""
sim/touch.py - simulated touchscreen, fed by scenario "tap" events.

A tap is (x, y) or a button name. Named taps wait in the queue until a
button with that name is on screen (the UI registers its buttons after
every redraw), so a scenario can list taps ahead of time. Sim taps are
already in screen pixels, so no calibration is needed.
"""

from drivers.touch import TouchBase


class SimTouch(TouchBase):
    def __init__(self, world):
        super().__init__(requires_calibration=False)
        self._world = world
        self._buttons = {}
        self._release_next = False

    def register_buttons(self, centers):
        """centers: {"button_name": (x, y)} for the screen now showing."""
        self._buttons = dict(centers)

    def _read_point(self):
        if self._release_next:           # every tap is one press then a release
            self._release_next = False
            return None
        self._world.update()
        queue = self._world.touch_queue
        if not queue:
            return None
        tap = queue[0]
        if isinstance(tap, str):
            if tap not in self._buttons:
                return None              # wait until that button is on screen
            tap = self._buttons[tap]
        queue.pop(0)
        self._release_next = True
        return tap
