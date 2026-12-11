"""
util/datefmt.py - format dates without relying on the platform's epoch
(MicroPython ports differ), using the standard days-to-civil-date method.
"""


def civil_from_days(days):
    """Days since 1970-01-01 -> (year, month, day)."""
    z = days + 719468
    era = (z if z >= 0 else z - 146096) // 146097
    doe = z - era * 146097
    yoe = (doe - doe // 1460 + doe // 36524 - doe // 146096) // 365
    y = yoe + era * 400
    doy = doe - (365 * yoe + yoe // 4 - yoe // 100)
    mp = (5 * doy + 2) // 153
    d = doy - (153 * mp + 2) // 5 + 1
    m = mp + 3 if mp < 10 else mp - 9
    return (y + 1 if m <= 2 else y, m, d)


def iso_from_unix(seconds):
    """Unix seconds (UTC) -> '2026-11-12T14:03:27Z'."""
    seconds = int(seconds)
    days, rem = divmod(seconds, 86400)
    y, m, d = civil_from_days(days)
    return "{:04d}-{:02d}-{:02d}T{:02d}:{:02d}:{:02d}Z".format(
        y, m, d, rem // 3600, (rem // 60) % 60, rem % 60)


def iso_from_tuple(t):
    """A time.gmtime()-style tuple -> '2026-11-12T14:03:27Z'."""
    return "{:04d}-{:02d}-{:02d}T{:02d}:{:02d}:{:02d}Z".format(*t[:6])
