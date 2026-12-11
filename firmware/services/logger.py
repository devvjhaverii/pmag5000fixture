"""
services/logger.py - one CSV log per run, written as the run happens.

    logs/run_0001.csv, logs/run_0002.csv, ...

Columns:  run, cycle, time_utc, result, detail
Results:  RUN_START, PASS, FAIL, STOPPED, ESTOP, RESUMED, RUN_COMPLETE, RUN_ABORTED

detail holds the fault code and text, and for interrupted attempts the
step reached ("step=10"). Step 9 is the shot, so the true number of
ProMag actuations = PASS rows + interrupted/failed rows with step >= 10.

After a power loss the log is the most up-to-date record, so recover_count()
restores the exact count from it (the count file is saved less often).
"""

import os

PASS_RESULT = "PASS"
HEADER = "run,cycle,time_utc,result,detail\n"


class CycleLogger:
    def __init__(self, log_dir, clock, flush_every_n, min_free_kb):
        self.log_dir = log_dir
        self._clock = clock
        self._flush_every = max(1, flush_every_n)
        self._min_free = min_free_kb * 1024
        self._buffer = []
        self.run_number = None
        self.path = None
        self.deleted = []           # log files removed to free space
        _ensure_dir(log_dir)

    # ------------------------------------------------------------------
    def on_event(self, event, data):
        if event == "run_started":
            self._new_run_file()
            self._row(None, "RUN_START", "target={} side={}".format(data["target"], data["fire_side"]))
        elif self.path is None:
            return                  # nothing to log outside a run (e.g. homing faults)
        elif event == "cycle_passed":
            self._row(data["cycle"], PASS_RESULT, "")
        elif event == "fault":
            self._row(data.get("cycle"), "FAIL",
                      "{}: {}{}".format(data["code"], data["text"], _step(data)), flush=True)
        elif event == "stopped":
            self._row(data["cycle"], "STOPPED", _step(data).strip(), flush=True)
        elif event == "estop":
            self._row(data.get("cycle"), "ESTOP", _step(data).strip(), flush=True)
        elif event == "resumed":
            self._row(data["cycle"], "RESUMED", "", flush=True)
        elif event == "run_complete":
            self._row(None, "RUN_COMPLETE", "count={}".format(data["count"]), flush=True)
            self.path = None
        elif event == "run_aborted":
            self._row(None, "RUN_ABORTED", "count={}".format(data["count"]), flush=True)
            self.path = None

    def flush(self):
        if not self._buffer or self.path is None:
            return
        with open(self.path, "a") as f:
            for line in self._buffer:
                f.write(line)
        self._buffer = []

    # ------------------------------------------------------------------
    def recover_count(self, counter):
        """After a power loss: reopen the unfinished run's log and, if it
        holds more PASS rows than the saved count, restore the count."""
        if not counter.active:
            return False
        runs = self._run_files()
        if not runs:
            return False
        self.run_number, name = runs[-1]
        self.path = self.log_dir + "/" + name
        passes = 0
        with open(self.path) as f:
            for line in f:
                parts = line.split(",")
                if len(parts) > 3 and parts[3] == PASS_RESULT:
                    passes += 1
        if passes > counter.count:
            counter.count = passes
            counter.save()
            return True
        return False

    # ------------------------------------------------------------------
    def _new_run_file(self):
        self.flush()
        runs = self._run_files()
        self.run_number = (runs[-1][0] + 1) if runs else 1
        self._free_space(runs)
        self.path = "{}/run_{:04d}.csv".format(self.log_dir, self.run_number)
        with open(self.path, "w") as f:
            f.write(HEADER)

    def _row(self, cycle, result, detail, flush=False):
        line = "{},{},{},{},\"{}\"\n".format(
            self.run_number, "" if cycle is None else cycle, self._clock.now_iso(),
            result, detail.replace('"', "'"))
        self._buffer.append(line)
        if flush or len(self._buffer) >= self._flush_every:
            self.flush()

    def _run_files(self):
        """[(run_number, filename)] sorted oldest first."""
        out = []
        for name in os.listdir(self.log_dir):
            if name.startswith("run_") and name.endswith(".csv"):
                try:
                    out.append((int(name[4:-4]), name))
                except ValueError:
                    pass
        out.sort()
        return out

    def _free_space(self, runs):
        """Delete the oldest logs while free flash is below LOG_MIN_FREE_KB."""
        while runs:
            free = self.free_bytes()
            if free is None or free >= self._min_free:
                return
            _, name = runs.pop(0)
            os.remove(self.log_dir + "/" + name)
            self.deleted.append(name)

    def free_bytes(self):
        """Free space on the log's file system, or None if unknown."""
        try:
            st = os.statvfs(self.log_dir)
            return st[0] * st[3]
        except (AttributeError, OSError):
            return None


def _step(data):
    step = data.get("step")
    return "" if step is None else " step={}".format(step)


def _ensure_dir(path):
    try:
        os.mkdir(path)
    except OSError:
        pass                        # already exists
