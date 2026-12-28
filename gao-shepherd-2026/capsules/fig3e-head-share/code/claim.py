"""
Fig. 3E: the shares of the head and of the hands in the approach of hands and nose.

The paper: "head movements also contributed more to the overall trajectory during sniff events (71 +/- 1% head
versus 29 +/- 1% hands)".
"""

import numpy

import foodsniff.capsule
import foodsniff.claims
import foodsniff.dandiset
import foodsniff.statistics

CAPSULE = "fig3e-head-share"
LOCATION = 'Results, "Hand and head movements are also tightly synchronized during food sniffs"; Fig. 3E'
TOLERANCE = 10.0


def main() -> None:
    arguments = foodsniff.capsule.arguments()
    recordings = foodsniff.capsule.load(arguments.manifest)
    rows = foodsniff.capsule.head_hand_table(recordings)
    foodsniff.capsule.write_table(rows, path=arguments.out / "head_hand.tsv")
    subjects = sorted({row["subject"] for row in rows})
    hand = 100 * numpy.array(
        [numpy.median([row["hand_share"] for row in rows if row["subject"] == subject]) for subject in subjects]
    )
    hand_mean, hand_sd = foodsniff.statistics.mean_and_deviation(hand)
    head_mean = 100 - hand_mean
    evidence = (
        f"The median over each mouse's food sniffs of hand / (hand + head), then the mean and SD over {len(subjects)} "
        f"mice ({len(rows)} food sniffs). The paper does not say how it summarised across mice."
    )
    criterion = (
        f"Reproduced if within {TOLERANCE:.0f} percentage points of the reported share. Qualitatively reproduced if "
        "the head contributes more than half."
    )
    outcome = foodsniff.claims.grade(
        reproduced=foodsniff.claims.within(value=head_mean, reported=71, tolerance=TOLERANCE),
        qualitatively=head_mean > 50,
    )
    mice = {subject: round(float(value), 1) for subject, value in zip(subjects, hand)}
    claims = {
        "head-share": foodsniff.claims.number_claim(
            statement="The head contributes 71 +/- 1 % of the trajectory during sniff events.",
            location=LOCATION,
            value=round(head_mean, 1),
            text=f"{head_mean:.0f} ± {hand_sd:.0f} %",
            unit="%",
            reported={"value": 71, "spread": 1, "unit": "%"},
            criterion=criterion,
            outcome=outcome,
            evidence=evidence,
            detail={"hand_share_percent_by_mouse": mice},
        ),
        "hand-share": foodsniff.claims.number_claim(
            statement="The hands contribute 29 +/- 1 % of the trajectory during sniff events.",
            location=LOCATION,
            value=round(hand_mean, 1),
            text=f"{hand_mean:.0f} ± {hand_sd:.0f} %",
            unit="%",
            reported={"value": 29, "spread": 1, "unit": "%"},
            criterion=criterion,
            outcome=outcome,
            evidence=evidence,
            detail={"hand_share_percent_by_mouse": mice},
        ),
    }
    foodsniff.claims.write_claims(
        out=arguments.out, capsule=CAPSULE, claims=claims, assets=foodsniff.dandiset.read_manifest(arguments.manifest)
    )


if __name__ == "__main__":
    main()
