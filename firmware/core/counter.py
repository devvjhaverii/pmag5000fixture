"""
core/counter.py - the successful-cycle count, saved to flash.

Only fully successful cycles count. The run (target, count, fire side)
is saved every COUNT_SAVE_EVERY_N cycles and on every pause, so after a
power loss the fixture can offer to resume. Between saves the stored
count can lag by up to N-1 cycles (it never over-counts); the step 5 log
records every cycle and can fill that gap.

Writes go to a temporary file first, then replace the real one, so a
power cut mid-write cannot corrupt the saved count.
"""

import json
import os


class Counter:
    def __init__(self, path, save_every_n):
        self.path = path
        self.save_every_n = max(1, save_every_n)
        self.active = False
        self.target = 0
        self.count = 0
        self.fire_side = "front"

    def start(self, target, fire_side):
        self.active = True
        self.target = target
        self.count = 0
        self.fire_side = fire_side
        self.save()

    def add_pass(self):
        self.count += 1
        if self.count % self.save_every_n == 0 or self.count >= self.target:
            self.save()

    def done(self):
        return self.count >= self.target

    def finish(self):
        """End the run (complete or aborted)."""
        self.active = False
        self.save()

    def save(self):
        data = {"active": self.active, "target": self.target,
                "count": self.count, "fire_side": self.fire_side}
        tmp = self.path + ".tmp"
        with open(tmp, "w") as f:
            f.write(json.dumps(data))
        replace = getattr(os, "replace", None)   # CPython; Pico uses rename
        if replace:
            replace(tmp, self.path)
        else:
            os.rename(tmp, self.path)

    def load(self):
        """Restore a saved run. Returns True if an unfinished run was found."""
        try:
            with open(self.path) as f:
                data = json.loads(f.read())
        except (OSError, ValueError):
            return False
        self.active = bool(data.get("active", False))
        self.target = int(data.get("target", 0))
        self.count = int(data.get("count", 0))
        self.fire_side = data.get("fire_side", "front")
        return self.active
