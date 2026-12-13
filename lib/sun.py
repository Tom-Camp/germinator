"""Moving-sun light levels: base fill plus a band sweeping across the columns.

Pure Python so it also runs under CPython for testing.
"""
import math


def _smoothstep(x: float) -> float:
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    return x * x * (3 - 2 * x)


def column_levels(
    minute: int,
    window: tuple,
    columns: int,
    base: float = 0.4,
    width_min: float = 3.0,
    width_max: float = 14.0,
    ramp_min: int = 45,
    reverse: bool = False,
) -> list:
    """Per-column level 0.0-1.0 for local ``minute`` of the day.

    ``window`` is ``(start_hour, end_hour)``; lights are on during [start:00, end:00).
    The sun travels from column 0 at sunrise to the last column at sunset
    (mirrored if ``reverse``). Its band widens toward noon so the panel is
    nearly fully lit then. ``base`` is the share of light spread over every
    column; dawn and dusk fade in and out over ``ramp_min`` minutes.
    """
    start = window[0] * 60
    end = window[1] * 60
    day = end - start
    if columns < 1 or day <= 0 or not start <= minute < end:
        return [0.0] * max(columns, 0)

    elapsed = minute - start
    p = elapsed / day
    if ramp_min > 0:
        envelope = min(_smoothstep(elapsed / ramp_min), _smoothstep((end - minute) / ramp_min))
    else:
        envelope = 1.0

    sun_col = p * (columns - 1)
    if reverse:
        sun_col = (columns - 1) - sun_col
    sigma = width_min + (width_max - width_min) * math.sin(math.pi * p)
    two_sigma_sq = 2 * sigma * sigma
    band = 1 - base

    return [
        envelope * (base + band * math.exp(-((c - sun_col) ** 2) / two_sigma_sq))
        for c in range(columns)
    ]
