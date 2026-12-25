"""
Fig. 4D: the inspiratory and expiratory phases of food-sniff breaths against other breaths during food handling.

The paper: "the duration of the inspiratory phase was shorter for food sniffs [37 +/- 6 ms, median +/- m.a.d.,
D = 0.46, P = 6 x 10^-12, Kolmogorov-Smirnov (KS) test] compared to other breaths during general food handling
(45 +/- 8 ms). In contrast, expiratory durations were essentially identical."
"""

import numpy
import scipy.stats

import foodsniff.capsule
import foodsniff.claims
import foodsniff.dandiset
import foodsniff.statistics

CAPSULE = "fig4d-sniff-inspiration-duration"
LOCATION = 'Results, "Food sniffs differ from other modes of sniffing"; Fig. 4D'
TOLERANCE_MS = 8.0


def main() -> None:
    arguments = foodsniff.capsule.arguments()
    recordings = foodsniff.capsule.load(arguments.manifest)
    rows = []
    for recording in recordings:
        if recording.breaths is None or len(recording.breaths) < 2 or recording.food != foodsniff.capsule.PELLET:
            continue
        sniff = foodsniff.capsule.food_sniff_breaths(recording)
        held = recording.food_in_hand(recording.breaths.inspiration_start)
        for index in numpy.flatnonzero(held):
            rows.append(
                {
                    "subject": recording.subject,
                    "session": recording.name,
                    "food_sniff": bool(sniff[index]),
                    "inspiration_ms": 1000 * recording.breaths.inspiration_duration[index],
                    "expiration_ms": 1000 * recording.breaths.expiration_duration[index],
                }
            )
    foodsniff.capsule.write_table(rows, path=arguments.out / "breath_phases.tsv")
    sniff = numpy.array([row["food_sniff"] for row in rows])
    inspiration = numpy.array([row["inspiration_ms"] for row in rows])
    expiration = numpy.array([row["expiration_ms"] for row in rows])
    present = numpy.isfinite(expiration)

    sniff_median, sniff_spread = foodsniff.statistics.median_and_deviation(inspiration[sniff])
    other_median, other_spread = foodsniff.statistics.median_and_deviation(inspiration[~sniff])
    shorter = scipy.stats.ks_2samp(inspiration[sniff], inspiration[~sniff])
    same = scipy.stats.ks_2samp(expiration[sniff & present], expiration[~sniff & present])
    sniff_expiration = float(numpy.median(expiration[sniff & present]))
    other_expiration = float(numpy.median(expiration[~sniff & present]))
    supported = bool(sniff_median < other_median and shorter.pvalue < 0.05)

    evidence = (
        f"{int(sniff.sum())} food-sniff breaths and {int((~sniff).sum())} other breaths with a pellet in hand, pooled over "
        f"{len({row['subject'] for row in rows})} mice. A food-sniff breath is the one closest to a food sniff, as the authors "
        "flag it, and the expiration is the one that follows the inspiration (foodsniff.breathing.detect_breaths)."
    )
    criterion = (
        f"Reproduced if within {TOLERANCE_MS:.0f} ms of the reported median, the larger reported m.a.d. Qualitatively "
        "reproduced if food-sniff inspirations are shorter with a KS test below 0.05."
    )
    claims = {
        "food-sniff-inspiration": foodsniff.claims.number_claim(
            statement="The inspiratory phase of food sniffs lasts 37 +/- 6 ms (median +/- m.a.d.).",
            location=LOCATION,
            value=round(sniff_median, 1),
            text=f"{sniff_median:.0f} ± {sniff_spread:.0f} ms",
            unit="ms",
            reported={"value": 37, "mad": 6, "unit": "ms"},
            criterion=criterion,
            outcome=foodsniff.claims.grade(
                reproduced=foodsniff.claims.within(value=sniff_median, reported=37, tolerance=TOLERANCE_MS),
                qualitatively=supported,
            ),
            evidence=evidence,
        ),
        "other-inspiration": foodsniff.claims.number_claim(
            statement="The inspiratory phase of other breaths during food handling lasts 45 +/- 8 ms.",
            location=LOCATION,
            value=round(other_median, 1),
            text=f"{other_median:.0f} ± {other_spread:.0f} ms",
            unit="ms",
            reported={"value": 45, "mad": 8, "unit": "ms"},
            criterion=criterion,
            outcome=foodsniff.claims.grade(
                reproduced=foodsniff.claims.within(value=other_median, reported=45, tolerance=TOLERANCE_MS),
                qualitatively=supported,
            ),
            evidence=evidence,
        ),
        "food-sniff-inspirations-shorter": foodsniff.claims.test_claim(
            statement="The inspiratory phase is shorter for food sniffs than for other breaths during food handling (D = 0.46, P = 6e-12, KS test).",
            location=LOCATION,
            text=f"D = {shorter.statistic:.2f}, P = {shorter.pvalue:.1e}",
            test={
                "name": "Two-sample Kolmogorov-Smirnov test, two-sided",
                "criterion": "the food-sniff median is lower and p is below 0.05",
                "D": float(shorter.statistic),
                "p": float(shorter.pvalue),
                "n_food_sniff": int(sniff.sum()),
                "n_other": int((~sniff).sum()),
            },
            supported=supported,
            reported={"D": 0.46, "p": 6e-12},
            criterion="Reproduced if the test supports the statement.",
            outcome=foodsniff.claims.grade(reproduced=supported, qualitatively=False),
            evidence=evidence,
        ),
        "expirations-alike": foodsniff.claims.test_claim(
            statement="Expiratory durations are essentially identical for food sniffs and other breaths during food handling.",
            location=LOCATION,
            text=f"{sniff_expiration:.0f} ms against {other_expiration:.0f} ms, D = {same.statistic:.2f}",
            test={
                "name": "Two-sample Kolmogorov-Smirnov test of the expiratory durations, two-sided",
                "criterion": "the medians differ by less than 10 % of the other breaths' median",
                "D": float(same.statistic),
                "p": float(same.pvalue),
                "food_sniff_median_ms": sniff_expiration,
                "other_median_ms": other_expiration,
            },
            supported=abs(sniff_expiration - other_expiration) < 0.1 * other_expiration,
            reported={"text": "essentially identical"},
            criterion="Reproduced if the test supports the statement.",
            outcome=foodsniff.claims.grade(
                reproduced=abs(sniff_expiration - other_expiration) < 0.1 * other_expiration, qualitatively=False
            ),
            evidence=evidence,
        ),
    }
    foodsniff.claims.write_claims(
        out=arguments.out, capsule=CAPSULE, claims=claims, assets=foodsniff.dandiset.read_manifest(arguments.manifest)
    )


if __name__ == "__main__":
    main()
