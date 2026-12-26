"""
Fig. 4h: reconstruction errors of imagined navigation against sole treadmill walking.

The paper: "The reconstruction errors for imagined positions were significantly smaller (delta-delta = -0.43,
95% CI -0.46 to -0.40, P < 0.001) than those derived from the control condition." And the caption: "In both
real-world (left) and imagined (middle) navigation conditions, the errors clustered around zero [...]. However,
during sole treadmill walking (right), this clustering around zero was absent."
"""

import matplotlib.pyplot
import numpy

import navigation.criteria as criteria
import navigation.nwb
import navigation.statistics as statistics
import stamped.claims
import stamped.dandiset
import stamped.tables

CAPSULE = "fig4h-imagined-position"
LOCATION = 'Results, "Reconstructing imagined positions"; Fig. 4h'
LABELS = {"real": "real-world", "imagined": "imagined", "control": "control"}


def difference(first: numpy.ndarray, second: numpy.ndarray, /) -> float:
    return statistics.median_absolute_error(first) - statistics.median_absolute_error(second)


def v_test(angles: numpy.ndarray, /) -> float:
    """One-sided P of the V test that the angles cluster around zero, with a normal approximation."""
    import scipy.stats

    statistic = numpy.sqrt(2 * len(angles)) * numpy.mean(numpy.cos(angles))
    probability = float(scipy.stats.norm.sf(statistic))
    return probability


def main() -> None:
    arguments = stamped.tables.arguments()
    figures = navigation.nwb.load(arguments.manifest)
    errors = figures.errors

    change = difference(errors["imagined"], errors["control"])
    low, high = statistics.bootstrap_interval(
        difference, errors["imagined"], errors["control"], random=statistics.generator()
    )
    probability = statistics.label_permutation(errors["imagined"], errors["control"], random=statistics.generator(1))

    rows = []
    figure, axes = matplotlib.pyplot.subplots(1, 3, figsize=(10, 3.5), subplot_kw={"projection": "polar"})
    for axis, condition in zip(axes, navigation.nwb.CONDITIONS):
        direction, length = statistics.circular_mean(errors[condition])
        rows.append(
            {
                "condition": condition,
                "samples": len(errors[condition]),
                "median_absolute_error_rad": statistics.median_absolute_error(errors[condition]),
                "mean_direction_deg": float(numpy.degrees(direction)),
                "resultant_length": length,
                "mean_cosine": float(numpy.mean(numpy.cos(errors[condition]))),
                "v_test_p": v_test(errors[condition]),
            }
        )
        axis.hist(errors[condition], bins=figures.error_bin_edges, density=True)
        axis.set(title=LABELS[condition], ylim=(0, 0.6))
    figure.savefig(arguments.out / "error_histograms.png", dpi=100, bbox_inches="tight")
    stamped.tables.write_table(rows, path=arguments.out / "reconstruction_errors.tsv")
    by_condition = {row["condition"]: row for row in rows}

    floor = 1 / (1 + statistics.PERMUTATIONS)
    evidence = (
        f"The file holds {len(errors['imagined'])} reconstruction errors per condition as complex numbers of "
        "length one. Delta is the median size of the error angle, in radians. The errors are taken as given: the "
        "file holds no theta series of single channels or trials, so neither the model nor the time warping of "
        "the imagined trials can be run again."
    )
    statement = "The reconstruction errors for imagined positions were significantly smaller than those derived from the control condition."

    def clustering(condition: str, *, statement: str, expected: bool) -> dict:
        row = by_condition[condition]
        clustered = row["mean_cosine"] > 0 and row["v_test_p"] < 0.05
        return stamped.claims.test_claim(
            statement=statement,
            location=LOCATION,
            text=f"mean cosine of the error {row['mean_cosine']:.2f}, mean direction {row['mean_direction_deg']:.0f} degrees",
            test={
                "name": "V test that the error angles cluster around zero",
                "mean_cosine": round(row["mean_cosine"], 4),
                "mean_direction_deg": round(row["mean_direction_deg"], 1),
                "resultant_length": round(row["resultant_length"], 4),
                "p": row["v_test_p"],
            },
            supported=clustered == expected,
            reported={"text": "errors cluster around zero" if expected else "no clustering around zero"},
            criterion=(
                "The paper gives no number. Qualitatively reproduced if the V test at 0.05 "
                + ("finds" if expected else "does not find")
                + " the errors clustered around zero. The test treats neighbouring samples as independent."
            ),
            outcome=stamped.claims.grade(reproduced=False, qualitatively=clustered == expected),
            evidence=evidence,
        )

    claims = {
        "error-difference": stamped.claims.number_claim(
            statement=statement,
            location=LOCATION,
            value=round(change, 4),
            text=f"{change:.2f} rad",
            unit="rad",
            reported={"value": -0.43, "unit": "rad"},
            criterion=criteria.NUMBER,
            outcome=criteria.number(change, reported="-0.43"),
            evidence=evidence,
            detail={
                "imagined_median_error_rad": by_condition["imagined"]["median_absolute_error_rad"],
                "control_median_error_rad": by_condition["control"]["median_absolute_error_rad"],
            },
        ),
        "interval": stamped.claims.number_claim(
            statement=statement + " (95% confidence interval)",
            location=LOCATION,
            value=round(low, 4),
            text=f"{low:.2f} to {high:.2f} rad",
            unit="rad",
            reported={"text": "-0.46 to -0.40"},
            criterion=criteria.INTERVAL,
            outcome=criteria.interval((low, high), reported=("-0.46", "-0.40")),
            evidence=evidence
            + f" The paper does not name the method of its interval. Errors are resampled with replacement here, "
            f"{statistics.BOOTSTRAPS} times, which treats neighbouring samples as independent.",
        ),
        "permutation-test": stamped.claims.test_claim(
            statement=statement + " (permutation test)",
            location=LOCATION,
            text=stamped.claims.probability_text(probability, floor=floor),
            test={
                "name": "one-sided permutation test: labels of the errors of imagined navigation and of the control condition reassigned at random",
                "p": probability,
                "permutations": statistics.PERMUTATIONS,
            },
            supported=probability < 0.05,
            reported={"p": "< 0.001"},
            criterion=criteria.PROBABILITY,
            outcome=criteria.probability(probability, below=0.001),
            evidence=evidence,
        ),
        "real-world-clustering": clustering(
            "real",
            statement="In real-world navigation, the reconstruction errors clustered around zero.",
            expected=True,
        ),
        "imagined-clustering": clustering(
            "imagined",
            statement="In imagined navigation, the reconstruction errors clustered around zero.",
            expected=True,
        ),
        "control-no-clustering": clustering(
            "control",
            statement="During sole treadmill walking, the clustering of reconstruction errors around zero was absent.",
            expected=False,
        ),
    }
    stamped.claims.write_claims(
        out=arguments.out, capsule=CAPSULE, claims=claims, assets=stamped.dandiset.read_manifest(arguments.manifest)
    )


if __name__ == "__main__":
    main()
