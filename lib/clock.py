"""Local time for the light schedule (US Eastern with DST).

The RTC holds UTC after ``ntptime.settime()``. Pure Python, no ``machine``
import, so it also runs under CPython for testing.
"""
import time

STD_OFFSET = -5  # EST
DST_OFFSET = -4  # EDT
_SAKAMOTO = (0, 3, 2, 5, 0, 3, 5, 1, 4, 6, 2, 4)


def _weekday(year: int, month: int, day: int) -> int:
    """0 = Sunday."""
    if month < 3:
        year -= 1
    return (year + year // 4 - year // 100 + year // 400 + _SAKAMOTO[month - 1] + day) % 7


def _nth_sunday(year: int, month: int, n: int) -> int:
    first = _weekday(year, month, 1)
    return 1 + (7 - first) % 7 + 7 * (n - 1)


def is_dst(utc: tuple) -> bool:
    """US rule: 2nd Sunday of March 07:00 UTC to 1st Sunday of November 06:00 UTC."""
    year, month, day, hour = utc[0], utc[1], utc[2], utc[3]
    if 3 < month < 11:
        return True
    if month == 3:
        return (day, hour) >= (_nth_sunday(year, 3, 2), 7)
    if month == 11:
        return (day, hour) < (_nth_sunday(year, 11, 1), 6)
    return False


def utc_offset(utc: tuple | None = None) -> int:
    utc = utc or time.localtime()
    return DST_OFFSET if is_dst(utc) else STD_OFFSET


def minute_of_day(utc: tuple | None = None) -> int:
    """Local minutes since midnight, 0..1439."""
    utc = utc or time.localtime()
    return (utc[3] * 60 + utc[4] + utc_offset(utc) * 60) % 1440


def is_synced() -> bool:
    """False while the RTC still has its power-on date (NTP never succeeded)."""
    return time.localtime()[0] >= 2025
