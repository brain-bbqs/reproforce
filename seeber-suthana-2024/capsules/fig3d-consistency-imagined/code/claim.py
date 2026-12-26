"""
Fig. 3d: temporal consistency of theta dynamics, imagined navigation against sole treadmill walking.

The paper: "the temporal consistency across trials (Fig. 3b) was significantly higher for theta dynamics during
imagined navigation compared with the control condition (r_d = 0.15, 95% CI 0.09 to 0.26, P < 0.001, d = 1.83) of
sole treadmill walking (Fig. 3d)"
"""

import matplotlib.pyplot

import navigation.analyses
import navigation.criteria as criteria
import navigation.nwb
import navigation.statistics as statistics
import stamped.claims
import stamped.dandiset
import stamped.tables

CAPSULE = "fig3d-consistency-imagined"
CONDITION = "imagined"
LOCATION = 'Results, "Shared neural dynamics in real and imagined navigation"; Fig. 3d'
REPORTED = {"difference": "0.15", "ci": ("0.09", "0.26"), "d": "1.83"}


def main() -> None:
    arguments = stamped.tables.arguments()
    figures = navigation.nwb.load(arguments.manifest)

    rows = navigation.analyses.consistency_table(figures)
    stamped.tables.write_table(rows, path=arguments.out / "temporal_consistency.tsv")
    result = navigation.analyses.consistency_difference(figures, condition=CONDITION)

    figure, axis = matplotlib.pyplot.subplots(figsize=(4, 4))
    for position, condition in enumerate(("control", CONDITION)):
        axis.plot([position] * len(rows), [row[condition] for row in rows], "o", fillstyle="none")
    axis.set(xticks=[0, 1], xticklabels=["control", CONDITION], ylabel="temporal consistency [corr]", xlim=(-0.5, 1.5))
    axis.axhline(0, color="black", linewidth=0.8)
    figure.savefig(arguments.out / "temporal_consistency.png", dpi=100, bbox_inches="tight")

    evidence = (
        "The file holds the temporal consistency of each of the 18 channels in each condition, already averaged "
        "over 1,000 random splits of the trials, and the participant of each channel. It holds no trial, so the "
        "consistency values themselves are taken as given."
    )
    statement = "The temporal consistency across trials was significantly higher for theta dynamics during imagined navigation compared with the control condition of sole treadmill walking."
    floor = 1 / (1 + statistics.PERMUTATIONS)
    claims = {
        "difference": stamped.claims.number_claim(
            statement=statement,
            location=LOCATION,
            value=round(result["difference"], 4),
            text=f"{result['difference']:.2f}",
            unit="correlation coefficient",
            reported={"value": float(REPORTED["difference"]), "unit": "correlation coefficient"},
            criterion=criteria.NUMBER,
            outcome=criteria.number(result["difference"], reported=REPORTED["difference"]),
            evidence=evidence + " The value is the mean over channels of the difference to the control condition.",
            detail=result,
        ),
        "interval": stamped.claims.number_claim(
            statement=statement + " (95% confidence interval)",
            location=LOCATION,
            value=round(result["ci_low"], 4),
            text=f"{result['ci_low']:.2f} to {result['ci_high']:.2f}",
            unit="correlation coefficient",
            reported={"text": f"{REPORTED['ci'][0]} to {REPORTED['ci'][1]}"},
            criterion=criteria.INTERVAL,
            outcome=criteria.interval((result["ci_low"], result["ci_high"]), reported=REPORTED["ci"]),
            evidence=evidence
            + " Cluster bootstrap: participants are drawn with replacement, then the channels of each drawn "
            f"participant, {statistics.BOOTSTRAPS} times. The Methods name the method and not its levels.",
        ),
        "permutation-test": stamped.claims.test_claim(
            statement=statement + " (one-sided permutation test)",
            location=LOCATION,
            text=stamped.claims.probability_text(result["p"], floor=floor),
            test={
                "name": "one-sided permutation test, condition labels exchanged within each channel",
                "p": result["p"],
                "permutations": statistics.PERMUTATIONS,
            },
            supported=result["p"] < 0.05,
            reported={"p": "< 0.001"},
            criterion=criteria.PROBABILITY,
            outcome=criteria.probability(result["p"], below=0.001),
            evidence=evidence
            + " The paper's multilevel block permutation test restricts exchanges to each participant; exchanging "
            "the two condition labels of a channel does so. The family-wise error correction over the paper's "
            "comparisons is not applied.",
        ),
        "effect-size": stamped.claims.number_claim(
            statement=statement + " (Cohen's d)",
            location=LOCATION,
            value=round(result["d"], 3),
            text=f"{result['d']:.2f}",
            unit=None,
            reported={"value": float(REPORTED["d"])},
            criterion=criteria.NUMBER,
            outcome=criteria.number(result["d"], reported=REPORTED["d"]),
            evidence=evidence
            + " Cohen's d is the difference of the two condition means over the pooled sample standard deviation "
            "of the channels. The paper does not say which standard deviation it used: over the control "
            f"condition's alone d is {result['d_control_sd']:.2f}, and over that of the paired differences "
            f"{result['d_paired']:.2f}.",
        ),
    }
    stamped.claims.write_claims(
        out=arguments.out, capsule=CAPSULE, claims=claims, assets=stamped.dandiset.read_manifest(arguments.manifest)
    )


if __name__ == "__main__":
    main()
