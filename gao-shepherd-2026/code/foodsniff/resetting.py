"""The regression of cophase on phase around food sniffs, shared by the two capsules of Fig. 2G to 2I."""

import numpy
import scipy.stats

from . import analyses, capsule, statistics

CYCLES = (-2, -1, 0, 1, 2)


def regressions(recordings: list[capsule.Recording], /) -> tuple[list[dict], list[dict]]:
    """One row per sniff with its phase and cophases, and one row per mouse and cycle with slope and R squared."""
    points: dict[str, list] = {}
    events = []
    table = capsule.latency_table(recordings)
    for recording in recordings:
        times = numpy.array([row["sniff_time_s"] for row in table if row["path"] == recording.row["path"]])
        if len(times) == 0 or len(recording.breaths) < 6:
            continue
        phase, cophase = analyses.reset_coordinates(
            sniff_times=times, inspiration_starts=recording.breaths.inspiration_start, cycles=CYCLES
        )
        for index in range(len(phase)):
            row = {"subject": recording.subject, "session": recording.name, "phase": phase[index]}
            row.update({f"cophase_cycle_{cycle}": cophase[index, column] for column, cycle in enumerate(CYCLES)})
            events.append(row)
        points.setdefault(recording.subject, []).append((phase, cophase))
    fits = []
    for subject, pieces in points.items():
        phase = numpy.concatenate([piece[0] for piece in pieces])
        cophase = numpy.concatenate([piece[1] for piece in pieces])
        for column, cycle in enumerate(CYCLES):
            fit = scipy.stats.linregress(phase, cophase[:, column])
            fits.append(
                {
                    "subject": subject,
                    "cycle": cycle,
                    "events": len(phase),
                    "slope": fit.slope,
                    "r_squared": fit.rvalue**2,
                }
            )
    return events, fits


def across_mice(fits: list[dict], /, *, measure: str) -> dict[int, dict]:
    """For each cycle, the mice's values of ``measure`` with their median and median absolute deviation."""
    summary = {}
    for cycle in CYCLES:
        values = numpy.array([fit[measure] for fit in fits if fit["cycle"] == cycle])
        median, deviation = statistics.median_and_deviation(values)
        summary[cycle] = {"values": [round(float(value), 4) for value in values], "median": median, "mad": deviation}
    return summary
