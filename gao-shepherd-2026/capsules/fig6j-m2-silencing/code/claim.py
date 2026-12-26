"""
Fig. 6I and 6J: food sniffs during optogenetic silencing of secondary motor cortex.

The paper: "Quantification across mice confirmed nearly complete cessation of food sniffs during photostimulation
(36.6 +/- 13.3 events/min baseline rate, averaged 2 s before and after photostimulation; 4.2 +/- 2.3 events/min
during photostimulation; median +/- m.a.d., n = 6 mice, Wilcoxon signed-rank test, W = 0, P = 0.031)".
"""

import numpy

import foodsniff.analyses
import foodsniff.capsule
import foodsniff.claims
import foodsniff.dandiset
import foodsniff.statistics

CAPSULE = "fig6j-m2-silencing"
LOCATION = 'Results, "Motor cortex silencing blocks food sniffs"; Fig. 6I and 6J'


def main() -> None:
    arguments = foodsniff.capsule.arguments()
    recordings = foodsniff.capsule.load(arguments.manifest, breaths=False)
    rows = foodsniff.capsule.laser_rate_table(recordings)
    foodsniff.capsule.write_table(rows, path=arguments.out / "rates.tsv")
    off = numpy.array([row["off_rate_per_min"] for row in rows])
    on = numpy.array([row["on_rate_per_min"] for row in rows])
    off_median, off_spread = foodsniff.statistics.median_and_deviation(off)
    on_median, on_spread = foodsniff.statistics.median_and_deviation(on)
    test = foodsniff.analyses.signed_rank(off, on)
    suppressed = bool(numpy.all(on < off) and test["p"] < 0.05)

    evidence = (
        f"{sum(row['trains'] for row in rows)} trains of 2 s photostimulation (50 Hz, 5 ms pulses, from the laser channel of "
        f"DigitalInput) of {len(rows)} mice, kept as the authors' notebook keeps them: at least 4 s from other trains and "
        "2 s inside the food-handling window. As in that notebook, the rate of a train is the number of food sniffs in "
        "its 2 s times 30, the baseline is the mean of the same for the 2 s before and the 2 s after, and a mouse's "
        "rate is the mean over its trains (foodsniff.analyses.train_rates)."
    )
    criterion = (
        "Reproduced if within the reported m.a.d. of the reported median. Qualitatively reproduced if every mouse "
        "sniffs less during photostimulation and the signed-rank test is below 0.05."
    )
    claims = {
        "baseline-rate": foodsniff.claims.number_claim(
            statement="The baseline rate, averaged 2 s before and after photostimulation, is 36.6 +/- 13.3 events/min (median +/- m.a.d., n = 6 mice).",
            location=LOCATION,
            value=round(off_median, 1),
            text=f"{off_median:.1f} ± {off_spread:.1f} events/min",
            unit="events/min",
            reported={"value": 36.6, "mad": 13.3, "unit": "events/min", "n": "6 mice"},
            criterion=criterion,
            outcome=foodsniff.claims.grade(
                reproduced=foodsniff.claims.within(value=off_median, reported=36.6, tolerance=13.3),
                qualitatively=suppressed,
            ),
            evidence=evidence,
            detail={"mice": {row["subject"]: round(row["off_rate_per_min"], 1) for row in rows}},
        ),
        "photostimulation-rate": foodsniff.claims.number_claim(
            statement="The rate during photostimulation is 4.2 +/- 2.3 events/min (median +/- m.a.d., n = 6 mice).",
            location=LOCATION,
            value=round(on_median, 1),
            text=f"{on_median:.1f} ± {on_spread:.1f} events/min",
            unit="events/min",
            reported={"value": 4.2, "mad": 2.3, "unit": "events/min", "n": "6 mice"},
            criterion=criterion,
            outcome=foodsniff.claims.grade(
                reproduced=foodsniff.claims.within(value=on_median, reported=4.2, tolerance=2.3),
                qualitatively=suppressed,
            ),
            evidence=evidence,
            detail={"mice": {row["subject"]: round(row["on_rate_per_min"], 1) for row in rows}},
        ),
        "silencing-suppresses-food-sniffs": foodsniff.claims.test_claim(
            statement="Food sniffs nearly cease during photostimulation of secondary motor cortex (W = 0, P = 0.031).",
            location=LOCATION,
            text=f"W = {test['W']:g}, P = {test['p']:.3f}",
            test={**test, "criterion": "every mouse sniffs less during photostimulation and p is below 0.05"},
            supported=suppressed,
            reported={"W": 0, "p": 0.031, "n": "6 mice"},
            criterion="Reproduced if the test supports the statement.",
            outcome=foodsniff.claims.grade(reproduced=suppressed, qualitatively=False),
            evidence=evidence,
        ),
    }
    foodsniff.claims.write_claims(
        out=arguments.out, capsule=CAPSULE, claims=claims, assets=foodsniff.dandiset.read_manifest(arguments.manifest)
    )


if __name__ == "__main__":
    main()
