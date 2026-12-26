"""The criteria that compare what a capsule computed with what the paper prints.

They are the same for every capsule, so that no criterion is fitted to one result. They were written after the
contents of the Dandiset had been read, and before any capsule ran.
"""

import numpy

import stamped.claims

NUMBER = (
    "Reproduced if the value rounds to the number the paper prints. Qualitatively reproduced if it has the same "
    "sign and lies within 20% of it."
)
INTERVAL = (
    "Reproduced if both bounds round to the bounds the paper prints. Qualitatively reproduced if the interval lies "
    "on the same side of zero, or includes zero, as the printed one does."
)
PROBABILITY = (
    "Reproduced if P is below the bound the paper prints (P < 0.001), or, where the paper prints a value, on the "
    "same side of 0.05 and within a factor of three of it. Qualitatively reproduced if only on the same side of 0.05."
)


def number(value: float, /, *, reported: float | str) -> str:
    printed = float(reported)
    close = numpy.sign(value) == numpy.sign(printed) and abs(value - printed) <= 0.2 * abs(printed)
    outcome = stamped.claims.grade(
        reproduced=stamped.claims.rounds_to(value=value, reported=reported), qualitatively=bool(close)
    )
    return outcome


def interval(found: tuple[float, float], /, *, reported: tuple[float | str, float | str]) -> str:
    exact = all(stamped.claims.rounds_to(value=bound, reported=printed) for bound, printed in zip(found, reported))
    printed = (float(reported[0]), float(reported[1]))

    def side(bounds: tuple[float, float]) -> int:
        return 1 if bounds[0] > 0 else -1 if bounds[1] < 0 else 0

    outcome = stamped.claims.grade(reproduced=exact, qualitatively=side(found) == side(printed))
    return outcome


def probability(found: float, /, *, reported: float | None = None, below: float | None = None) -> str:
    """Grade a P value against a printed value, or against a printed bound such as P < 0.001."""
    if below is not None:
        outcome = stamped.claims.grade(reproduced=found < below, qualitatively=found < 0.05)
        return outcome
    same_side = (found < 0.05) == (reported < 0.05)
    ratio = max(found, reported) / max(min(found, reported), 1e-12)
    outcome = stamped.claims.grade(reproduced=same_side and ratio <= 3, qualitatively=same_side)
    return outcome
