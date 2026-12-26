"""
Fig. 4B: the breathing rate while mice handle food.

The paper: "during food handling epochs, the overall breathing rate (excluding food sniffs) was lower, at ~6 Hz
(5.9 +/- 1.8 Hz, 170 +/- 44 ms)".
"""

import numpy

import foodsniff.capsule
import foodsniff.claims
import foodsniff.dandiset
import foodsniff.statistics

CAPSULE = "fig4b-handling-breathing-rate"
LOCATION = 'Results, "Food sniffs differ from other modes of sniffing"; Fig. 4B'
TOLERANCE_MS = 44.0


def main() -> None:
    arguments = foodsniff.capsule.arguments()
    recordings = foodsniff.capsule.load(arguments.manifest)
    intervals: dict[str, list] = {}
    for recording in recordings:
        if recording.breaths is None or len(recording.breaths) < 2 or recording.food != foodsniff.capsule.PELLET:
            continue
        starts = recording.breaths.inspiration_start
        sniff = foodsniff.capsule.food_sniff_breaths(recording)
        held = recording.food_in_hand(starts)
        keep = held[:-1] & held[1:] & ~sniff[:-1] & ~sniff[1:]
        intervals.setdefault(recording.subject, []).append(1000 * numpy.diff(starts)[keep])
    mice = {subject: numpy.concatenate(pieces) for subject, pieces in intervals.items()}
    rows = [
        {
            "subject": subject,
            "breaths": len(values),
            "median_interval_ms": float(numpy.median(values)),
            "rate_hz": 1000 / float(numpy.median(values)),
        }
        for subject, values in mice.items()
    ]
    foodsniff.capsule.write_table(rows, path=arguments.out / "breathing_rate.tsv")
    medians = numpy.array([row["median_interval_ms"] for row in rows])
    interval, interval_spread = foodsniff.statistics.median_and_deviation(medians)
    rate, rate_spread = foodsniff.statistics.median_and_deviation(1000 / medians)
    pooled = float(numpy.median(numpy.concatenate(list(mice.values()))))
    evidence = (
        f"Intervals between successive inspiration starts of {sum(row['breaths'] for row in rows)} breaths of {len(rows)} "
        "mice, kept when both inspirations carry the authors' label of a pellet in hand (annotations/handling_windows.tsv) "
        f"and neither is the breath closest to a food sniff. The median over mice of each mouse's median. The pooled "
        f"median is {pooled:.0f} ms."
    )
    criterion = (
        f"Reproduced if within {TOLERANCE_MS:.0f} ms, or its equivalent in rate, of the reported value, which is the "
        "reported m.a.d. Qualitatively reproduced if the rate is between 4 and 8 Hz."
    )
    outcome = foodsniff.claims.grade(
        reproduced=foodsniff.claims.within(value=interval, reported=170, tolerance=TOLERANCE_MS),
        qualitatively=4 <= rate <= 8,
    )
    claims = {
        "breathing-interval": foodsniff.claims.number_claim(
            statement="During food handling, excluding food sniffs, the breathing cycle lasts 170 +/- 44 ms (median +/- m.a.d.).",
            location=LOCATION,
            value=round(interval, 1),
            text=f"{interval:.0f} ± {interval_spread:.0f} ms",
            unit="ms",
            reported={"value": 170, "mad": 44, "unit": "ms"},
            criterion=criterion,
            outcome=outcome,
            evidence=evidence,
            detail={"mice": {row["subject"]: round(row["median_interval_ms"], 1) for row in rows}},
        ),
        "breathing-rate": foodsniff.claims.number_claim(
            statement="During food handling, excluding food sniffs, the breathing rate is 5.9 +/- 1.8 Hz (median +/- m.a.d.).",
            location=LOCATION,
            value=round(rate, 2),
            text=f"{rate:.1f} ± {rate_spread:.1f} Hz",
            unit="Hz",
            reported={"value": 5.9, "mad": 1.8, "unit": "Hz"},
            criterion=criterion,
            outcome=outcome,
            evidence=evidence,
        ),
    }
    foodsniff.claims.write_claims(
        out=arguments.out, capsule=CAPSULE, claims=claims, assets=foodsniff.dandiset.read_manifest(arguments.manifest)
    )


if __name__ == "__main__":
    main()
