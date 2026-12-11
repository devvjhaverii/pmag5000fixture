"""tests/fsutil.py - small file helpers for tests (MicroPython has no shutil)."""

import os


def remove_tree(path):
    try:
        names = os.listdir(path)
    except OSError:
        return
    for name in names:
        full = path + "/" + name
        try:
            os.remove(full)
        except OSError:
            remove_tree(full)
    try:
        os.rmdir(path)
    except OSError:
        pass


def read_rows(path):
    """CSV rows as lists (detail column keeps its quotes stripped)."""
    rows = []
    with open(path) as f:
        for line in f:
            parts = line.rstrip("\n").split(",", 4)
            if len(parts) == 5:
                parts[4] = parts[4].strip('"')
            rows.append(parts)
    return rows
