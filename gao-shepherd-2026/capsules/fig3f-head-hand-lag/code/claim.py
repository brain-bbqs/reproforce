"""
Fig. 3F: the time between the extrema of the head and hand trajectories.

The paper: "the inflection of the head trajectory slightly trailed that of the hands, with a lag of only
15.2 +/- 9.4 ms (median +/- m.a.d.)".
"""

import numpy

import foodsniff.analyses
import foodsniff.capsule
import foodsniff.claims
import foodsniff.dandiset

CAPSULE = "fig3f-head-hand-lag"
LOCATION = 'Results, "Hand and head movements are also tightly synchronized during food sniffs"; Fig. 3F'
TOLERANCE_MS = 10.0


def main() -> None:
    arguments = foodsniff.capsule.arguments()
    recordings = foodsniff.capsule.load(arguments.manifest)
    rows = foodsniff.capsule.head_hand_table(recordings)
    foodsniff.capsule.write_table(rows, path=arguments.out / "head_hand.tsv")
    subjects = numpy.array([row["subject"] for row in rows])
    lag = 1000 * numpy.array([row["head_time_s"] - row["hand_time_s"] for row in rows])
    median, deviation = foodsniff.analyses.subject_averaged(lag, subjects=subjects)
    mice = foodsniff.analyses.per_subject(lag, subjects=subjects)
    evidence = (
        f"{len(rows)} food sniffs of {len(mice)} mice. The extremum of each trajectory is taken within 250 ms of the "
        "minimum of the hand-nose distance, after a 30 ms running average (foodsniff.analyses.head_and_hand), and the "
        "median is that of the distribution that averages the mice."
    )
    claims = {
        "head-hand-lag": foodsniff.claims.number_claim(
            statement="The extremum of the head trajectory trails that of the hands by 15.2 +/- 9.4 ms (median +/- m.a.d.).",
            location=LOCATION,
            value=round(median, 1),
            text=f"{median:.1f} ± {deviation:.1f} ms",
            unit="ms",
            reported={"value": 15.2, "mad": 9.4, "unit": "ms"},
            criterion=(
                f"Reproduced if within {TOLERANCE_MS:.0f} ms of the reported lag, about its reported m.a.d. Qualitatively "
                "reproduced if the head still trails the hands by less than 50 ms."
            ),
            outcome=foodsniff.claims.grade(
                reproduced=foodsniff.claims.within(value=median, reported=15.2, tolerance=TOLERANCE_MS),
                qualitatively=0 < median < 50,
            ),
            evidence=evidence,
            detail={"mice": mice},
        ),
        "head-hand-lag-spread": foodsniff.claims.number_claim(
            statement="The lag between the extrema of the head and hand trajectories has a median absolute deviation of 9.4 ms.",
            location=LOCATION,
            value=round(deviation, 1),
            text=f"{deviation:.1f} ms",
            unit="ms",
            reported={"value": 9.4, "unit": "ms"},
            criterion=f"Reproduced if within {TOLERANCE_MS:.0f} ms of the reported deviation.",
            outcome=foodsniff.claims.grade(
                reproduced=foodsniff.claims.within(value=deviation, reported=9.4, tolerance=TOLERANCE_MS),
                qualitatively=False,
            ),
            evidence=evidence
            + " The extremum of a single event's hand trajectory is often shallow, so its time scatters over the "
            "whole 100 ms search span.",
        ),
    }
    foodsniff.claims.write_claims(
        out=arguments.out, capsule=CAPSULE, claims=claims, assets=foodsniff.dandiset.read_manifest(arguments.manifest)
    )


if __name__ == "__main__":
    main()
