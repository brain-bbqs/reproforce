"""
Fig. 3E, inset: how far the head and the hands travel in a food sniff.

The paper: movement amplitudes "were overall twice as large for head than for hand trajectories (head: 2.0 +/- 0.3 mm,
hands: 1.0 +/- 0.2 mm, mean +/- SD of medians, n = 4 mice, P = 0.018, t test)".
"""

import numpy
import scipy.stats

import foodsniff.capsule
import foodsniff.claims
import foodsniff.dandiset
import foodsniff.statistics

CAPSULE = "fig3e-head-hand-amplitude"
LOCATION = 'Results, "Hand and head movements are also tightly synchronized during food sniffs"; Fig. 3E, inset'
TOLERANCE_MM = 0.5


def main() -> None:
    arguments = foodsniff.capsule.arguments()
    recordings = foodsniff.capsule.load(arguments.manifest)
    rows = foodsniff.capsule.head_hand_table(recordings)
    foodsniff.capsule.write_table(rows, path=arguments.out / "head_hand.tsv")
    subjects = sorted({row["subject"] for row in rows})
    head = numpy.array(
        [numpy.median([row["head_mm"] for row in rows if row["subject"] == subject]) for subject in subjects]
    )
    hand = numpy.array(
        [numpy.median([row["hand_mm"] for row in rows if row["subject"] == subject]) for subject in subjects]
    )
    head_mean, head_sd = foodsniff.statistics.mean_and_deviation(head)
    hand_mean, hand_sd = foodsniff.statistics.mean_and_deviation(hand)
    paired = scipy.stats.ttest_rel(head, hand)
    larger = bool(head_mean > hand_mean and paired.pvalue < 0.05)

    evidence = (
        f"{len(rows)} food sniffs of {len(subjects)} mice, the six recorded with a thermistor with a pellet in hand, since neither the Dandiset "
        "nor the authors' deposit says which four mice the paper used. Head and hand trajectories as in foodsniff.analyses.head_and_hand."
    )
    criterion = (
        f"Reproduced if the mean of the mice's medians is within {TOLERANCE_MM} mm of the reported one. Qualitatively "
        "reproduced if the head moves farther than the hands with a paired t test below 0.05."
    )
    mice = {
        subject: {"head_mm": round(float(a), 2), "hand_mm": round(float(b), 2)}
        for subject, a, b in zip(subjects, head, hand)
    }
    claims = {
        "head-amplitude": foodsniff.claims.number_claim(
            statement="The head travels 2.0 +/- 0.3 mm in a food sniff (mean +/- SD of medians, n = 4 mice).",
            location=LOCATION,
            value=round(head_mean, 2),
            text=f"{head_mean:.1f} ± {head_sd:.1f} mm",
            unit="mm",
            reported={"value": 2.0, "sd": 0.3, "unit": "mm", "n": "4 mice"},
            criterion=criterion,
            outcome=foodsniff.claims.grade(
                reproduced=foodsniff.claims.within(value=head_mean, reported=2.0, tolerance=TOLERANCE_MM),
                qualitatively=larger,
            ),
            evidence=evidence,
            detail={"mice": mice},
        ),
        "hand-amplitude": foodsniff.claims.number_claim(
            statement="The hands travel 1.0 +/- 0.2 mm in a food sniff (mean +/- SD of medians, n = 4 mice).",
            location=LOCATION,
            value=round(hand_mean, 2),
            text=f"{hand_mean:.1f} ± {hand_sd:.1f} mm",
            unit="mm",
            reported={"value": 1.0, "sd": 0.2, "unit": "mm", "n": "4 mice"},
            criterion=criterion,
            outcome=foodsniff.claims.grade(
                reproduced=foodsniff.claims.within(value=hand_mean, reported=1.0, tolerance=TOLERANCE_MM),
                qualitatively=larger,
            ),
            evidence=evidence,
            detail={"mice": mice},
        ),
        "head-moves-farther": foodsniff.claims.test_claim(
            statement="Movement amplitudes are larger for head than for hand trajectories (P = 0.018, t test).",
            location=LOCATION,
            text=f"t = {paired.statistic:.2f}, P = {paired.pvalue:.3f}",
            test={
                "name": "Paired t test of the mice's median head and hand amplitudes, two-sided",
                "criterion": "the head's mean is larger and p is below 0.05",
                "t": float(paired.statistic),
                "p": float(paired.pvalue),
                "n": len(subjects),
            },
            supported=larger,
            reported={"p": 0.018, "n": "4 mice"},
            criterion="Reproduced if the test supports the statement.",
            outcome=foodsniff.claims.grade(reproduced=larger, qualitatively=False),
            evidence=evidence,
        ),
    }
    foodsniff.claims.write_claims(
        out=arguments.out, capsule=CAPSULE, claims=claims, assets=foodsniff.dandiset.read_manifest(arguments.manifest)
    )


if __name__ == "__main__":
    main()
