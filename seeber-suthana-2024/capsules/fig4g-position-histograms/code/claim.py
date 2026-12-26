"""
Fig. 4g: histograms of actual against estimated relative position within a segment.

The caption: "An ideal reconstruction outcome would manifest as a diagonal pattern. Left: during real-world
navigation, the estimated positions (cross-validated) clustered closely around the actual physical positions
within each segment. Middle: during imagined navigation, the estimated positions also aligned consistently [...].
Right: however, during sole treadmill walking where imagined navigation was absent, reconstruction failed to
yield accurate results."
"""

import matplotlib.pyplot
import numpy

import navigation.nwb
import stamped.claims
import stamped.dandiset
import stamped.tables

CAPSULE = "fig4g-position-histograms"
LOCATION = 'Results, "Reconstructing imagined positions"; Fig. 4g'
BAND_PERCENT = 10.0
LABELS = {"real": "real-world navigation", "imagined": "imagined navigation", "control": "treadmill walking alone"}


def diagonal_ratio(histogram: numpy.ndarray, axis: numpy.ndarray, /) -> float:
    """Mean probability within ``BAND_PERCENT`` of the diagonal over the mean of the whole histogram.

    Relative position is circular, so 0% and 100% are the same position and the distance wraps around.
    """
    distance = numpy.abs(axis[:, None] - axis[None, :])
    distance = numpy.minimum(distance, 100 - distance)
    ratio = float(histogram[distance <= BAND_PERCENT].mean() / histogram.mean())
    return ratio


def main() -> None:
    arguments = stamped.tables.arguments()
    figures = navigation.nwb.load(arguments.manifest)

    ratios = {
        condition: diagonal_ratio(figures.histograms[condition], figures.histogram_axis)
        for condition in navigation.nwb.CONDITIONS
    }
    stamped.tables.write_table(
        [{"condition": condition, "diagonal_ratio": ratio} for condition, ratio in ratios.items()],
        path=arguments.out / "diagonal_ratio.tsv",
    )
    figure, axes = matplotlib.pyplot.subplots(1, 3, figsize=(10, 3.2), sharey=True)
    for axis, condition in zip(axes, navigation.nwb.CONDITIONS):
        axis.pcolormesh(
            figures.histogram_axis, figures.histogram_axis, figures.histograms[condition], vmin=0, vmax=4.5, cmap="jet"
        )
        axis.set(title=LABELS[condition], xlabel="estimated pos [%]", aspect="equal")
    axes[0].set(ylabel="actual pos [%]")
    figure.savefig(arguments.out / "position_histograms.png", dpi=100, bbox_inches="tight")

    evidence = (
        "The file holds one 91 by 91 histogram per condition, normalised to the value a uniform distribution "
        "would give. It does not say which axis is the actual position, which this measure does not depend on. "
        "The histograms are taken as given: the file holds no single estimate to rebuild them from."
    )

    def claim(condition: str, *, statement: str, above: bool) -> dict:
        ratio = ratios[condition]
        supported = ratio > 1.5 if above else ratio < 1.5
        return stamped.claims.test_claim(
            statement=statement,
            location=LOCATION,
            text=f"{ratio:.2f} times the chance level within {BAND_PERCENT:.0f}% of the diagonal",
            test={
                "name": "mean probability within 10% of segment length of the diagonal, over the mean of the histogram",
                "diagonal_ratio": round(ratio, 3),
            },
            supported=supported,
            reported={"text": "diagonal pattern" if above else "no diagonal pattern"},
            criterion=(
                "The paper gives no number. Qualitatively reproduced if the probability within 10% of the diagonal "
                + ("exceeds" if above else "stays below")
                + " one and a half times the mean of the histogram."
            ),
            outcome=stamped.claims.grade(reproduced=False, qualitatively=supported),
            evidence=evidence,
        )

    claims = {
        "real-world-diagonal": claim(
            "real",
            statement="During real-world navigation, the estimated positions clustered closely around the actual physical positions within each segment.",
            above=True,
        ),
        "imagined-diagonal": claim(
            "imagined",
            statement="During imagined navigation, the estimated positions also aligned consistently with the positions estimated from the duration of the imagination periods.",
            above=True,
        ),
        "control-no-diagonal": claim(
            "control",
            statement="During sole treadmill walking where imagined navigation was absent, reconstruction failed to yield accurate results.",
            above=False,
        ),
    }
    stamped.claims.write_claims(
        out=arguments.out, capsule=CAPSULE, claims=claims, assets=stamped.dandiset.read_manifest(arguments.manifest)
    )


if __name__ == "__main__":
    main()
