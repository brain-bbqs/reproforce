"""
Fig. 4d: reconstructed route representations of real-world against imagined navigation.

The paper: "Theta dynamics exhibited a significant correlation between real-world and imagined navigation
(r = 0.30, 95% CI 0.28 to 0.31, P = 0.003) (Fig. 4d and Extended Data Fig. 6h)."
"""

import matplotlib.pyplot
import numpy

import navigation.analyses
import navigation.criteria as criteria
import navigation.nwb
import navigation.statistics as statistics
import stamped.claims
import stamped.dandiset
import stamped.tables

CAPSULE = "fig4d-real-imagined-correlation"
LOCATION = 'Results, "Reconstructing imagined positions"; Fig. 4d'


def main() -> None:
    arguments = stamped.tables.arguments()
    figures = navigation.nwb.load(arguments.manifest)

    real = navigation.analyses.summed_routes(figures, condition="real")
    imagined = navigation.analyses.summed_routes(figures, condition="imagined")
    null = statistics.shift_null(real, imagined)
    coefficient = float(null[0])
    probability = statistics.shift_probability(null)
    low, high = statistics.paired_bootstrap_interval(
        statistics.correlation, real.ravel(order="F"), imagined.ravel(order="F"), random=statistics.generator()
    )

    # The points of the figure: means over 0.5 s, as the authors' plot_Figure4.m draws them.
    half = int(navigation.nwb.RATE / 2)
    bins = len(real) // half
    points = [
        {
            "component": component,
            "bin": index,
            "real": float(real[index * half : (index + 1) * half, column].mean() / 2),
            "imagined": float(imagined[index * half : (index + 1) * half, column].mean() / 2),
        }
        for column, component in enumerate(("cosine", "-sine"))
        for index in range(bins)
    ]
    stamped.tables.write_table(points, path=arguments.out / "half_second_bins.tsv")
    figure, axis = matplotlib.pyplot.subplots(figsize=(4, 4))
    axis.plot([point["real"] for point in points], [point["imagined"] for point in points], "o", fillstyle="none")
    axis.set(xlabel="real-world walks", ylabel="imagined walks", title=f"r = {coefficient:.2f}")
    figure.savefig(arguments.out / "real_against_imagined.png", dpi=100, bbox_inches="tight")

    evidence = (
        "The file holds, for each condition and route, the reconstructed cosine and -sine route representation "
        f"with every segment brought to one length, {len(real)} samples at 250 Hz. As in the authors' "
        "plot_Figure4.m, the left and the right route are summed, and the correlation is taken over every sample of "
        "both components."
    )
    statement = "Theta dynamics exhibited a significant correlation between real-world and imagined navigation."
    claims = {
        "correlation": stamped.claims.number_claim(
            statement=statement,
            location=LOCATION,
            value=round(coefficient, 4),
            text=f"{coefficient:.2f}",
            unit=None,
            reported={"value": 0.30},
            criterion=criteria.NUMBER,
            outcome=criteria.number(coefficient, reported="0.30"),
            evidence=evidence,
            detail={"samples": int(real.size), "half_second_bins": len(points)},
        ),
        "interval": stamped.claims.number_claim(
            statement=statement + " (95% confidence interval)",
            location=LOCATION,
            value=round(low, 4),
            text=f"{low:.2f} to {high:.2f}",
            unit=None,
            reported={"text": "0.28 to 0.31"},
            criterion=criteria.INTERVAL,
            outcome=criteria.interval((low, high), reported=("0.28", "0.31")),
            evidence=evidence
            + f" The paper does not name the method of its interval. Samples are resampled with replacement here, "
            f"{statistics.BOOTSTRAPS} times, which treats neighbouring samples as independent.",
        ),
        "shift-test": stamped.claims.test_claim(
            statement=statement + " (one-sided permutation test)",
            location=LOCATION,
            text=f"P = {probability:.3f}",
            test={
                "name": "share of the circular shifts of the imagined series against the real-world one whose correlation reaches the unshifted one",
                "p": probability,
                "shifts": len(null),
                "largest_shifted_correlation": round(float(numpy.max(null[1:])), 4),
            },
            supported=probability < 0.05,
            reported={"p": 0.003},
            criterion=criteria.PROBABILITY,
            outcome=criteria.probability(probability, reported=0.003),
            evidence=evidence
            + " The paper shifted the data at random 10,000 times; every circular shift of the averaged series is "
            "used here. The paper may have shifted single trials, which the Dandiset does not hold.",
        ),
    }
    stamped.claims.write_claims(
        out=arguments.out, capsule=CAPSULE, claims=claims, assets=stamped.dandiset.read_manifest(arguments.manifest)
    )


if __name__ == "__main__":
    main()
