"""
Fig. 4e: cross-correlation between theta dynamics and the route structure.

The paper: theta dynamics "were related to the route structure (Fig. 4a) for both real-world (r = 0.51, 95% CI
0.49 to 0.52, P < 0.001) and imagined navigation (r = 0.29, 95% CI 0.28 to 0.31, P = 0.010). However, no such
correlation was observed during treadmill walking alone (r = -0.01, 95% CI -0.03 to 0.01, P = 0.528)." And:
"Cross-correlations between theta-range dynamics and route layout, after normalizing for segment length
discrepancies, revealed four lateral peaks at multiples of the segment length."
"""

import matplotlib.pyplot
import numpy
import scipy.signal

import navigation.analyses
import navigation.criteria as criteria
import navigation.nwb
import navigation.statistics as statistics
import stamped.claims
import stamped.dandiset
import stamped.tables

CAPSULE = "fig4e-route-structure-correlation"
LOCATION = 'Results, "Reconstructing imagined positions"; Fig. 4e'
REPORTED = {
    "real": {"r": "0.51", "ci": ("0.49", "0.52"), "below": 0.001, "label": "real-world navigation"},
    "imagined": {"r": "0.29", "ci": ("0.28", "0.31"), "p": 0.010, "label": "imagined navigation"},
    "control": {"r": "-0.01", "ci": ("-0.03", "0.01"), "p": 0.528, "label": "treadmill walking alone"},
}
EXPECTED_LAGS = (-2, -1, 1, 2)
LAG_TOLERANCE = 0.15


def lag_zero(reconstruction: numpy.ndarray, model: numpy.ndarray, /) -> float:
    """``xcorr(..., 'coeff')`` at lag 0 of the -sine columns of stacked left and right routes, averaged over routes."""
    half = len(reconstruction) // 2
    values = [
        numpy.sum(a * b) / numpy.sqrt(numpy.sum(a * a) * numpy.sum(b * b))
        for a, b in ((reconstruction[:half], model[:half]), (reconstruction[half:], model[half:]))
    ]
    return float(numpy.mean(values))


def main() -> None:
    arguments = stamped.tables.arguments()
    figures = navigation.nwb.load(arguments.manifest)

    model = numpy.concatenate([figures.route_model_warped[direction][:, 1] for direction in navigation.nwb.DIRECTIONS])
    figure, axis = matplotlib.pyplot.subplots(figsize=(5, 4))
    rows, claims, peaks = [], {}, {}
    for condition, reported in REPORTED.items():
        lags, correlogram = navigation.analyses.route_correlogram(figures, condition=condition)
        null = navigation.analyses.route_shift_null(figures, condition=condition)
        coefficient = float(correlogram[lags == 0][0])
        probability = statistics.shift_probability(null)
        stacked = numpy.concatenate(
            [figures.reconstruction_warped[(condition, direction)][:, 1] for direction in navigation.nwb.DIRECTIONS]
        )
        half = len(stacked) // 2
        random = statistics.generator()
        draws = numpy.empty(statistics.BOOTSTRAPS)
        for index in range(statistics.BOOTSTRAPS):
            chosen = random.integers(0, half, size=half)
            chosen = numpy.concatenate([chosen, half + chosen])
            draws[index] = lag_zero(stacked[chosen], model[chosen])
        low, high = float(numpy.percentile(draws, 2.5)), float(numpy.percentile(draws, 97.5))

        found, _ = scipy.signal.find_peaks(correlogram, distance=figures.segment_samples // 2)
        peaks[condition] = [
            (float(lags[peak]), float(correlogram[peak])) for peak in found if 0.5 < abs(lags[peak]) < 2.5
        ]
        visible = numpy.abs(lags) <= 4
        axis.plot(lags[visible], correlogram[visible], label=reported["label"])
        rows.extend(
            {"condition": condition, "lag_segments": float(lag), "correlation": float(value)}
            for lag, value in zip(lags[visible][::25], correlogram[visible][::25])
        )

        label = reported["label"]
        evidence = (
            "The file holds the reconstructed -sine route representation of each condition and route and the "
            "-sine route structure, every segment brought to one length. As in the authors' plot_Figure4.m, the "
            "value is MATLAB's xcorr(..., 'coeff') at lag 0, averaged over the left and the right route."
        )
        statement = (
            f"Theta dynamics were related to the route structure for {label}."
            if condition != "control"
            else "No correlation between theta dynamics and the route structure was observed during treadmill walking alone."
        )
        claims[f"{condition}-correlation"] = stamped.claims.number_claim(
            statement=statement,
            location=LOCATION,
            value=round(coefficient, 4),
            text=f"{coefficient:.2f}",
            unit=None,
            reported={"value": float(reported["r"])},
            criterion=criteria.NUMBER,
            outcome=criteria.number(coefficient, reported=reported["r"]),
            evidence=evidence,
        )
        claims[f"{condition}-interval"] = stamped.claims.number_claim(
            statement=statement + " (95% confidence interval)",
            location=LOCATION,
            value=round(low, 4),
            text=f"{low:.2f} to {high:.2f}",
            unit=None,
            reported={"text": f"{reported['ci'][0]} to {reported['ci'][1]}"},
            criterion=criteria.INTERVAL,
            outcome=criteria.interval((low, high), reported=reported["ci"]),
            evidence=evidence
            + f" The paper does not name the method of its interval. Samples are resampled with replacement here, "
            f"{statistics.BOOTSTRAPS} times, which treats neighbouring samples as independent.",
        )
        printed = {"p": "< 0.001"} if "below" in reported else {"p": reported["p"]}
        claims[f"{condition}-shift-test"] = stamped.claims.test_claim(
            statement=statement + " (one-sided permutation test)",
            location=LOCATION,
            text=f"P = {probability:.3f}",
            test={
                "name": "share of the circular shifts of the reconstruction against the route structure whose lag-0 value reaches the unshifted one",
                "p": probability,
                "shifts": len(null),
            },
            supported=(probability < 0.05) if condition != "control" else (probability >= 0.05),
            reported=printed,
            criterion=criteria.PROBABILITY,
            outcome=criteria.probability(probability, reported=reported.get("p"), below=reported.get("below")),
            evidence=evidence
            + " Every circular shift of the averaged series is used. The route structure repeats once a segment, "
            "so a shift by a whole segment keeps much of the correlation, which a shift of single trials at "
            "random, if that is what the paper did, need not.",
        )
    axis.set(xlabel="lag [segment]", ylabel="corr", xlim=(-4, 4), ylim=(-0.6, 0.6))
    axis.legend()
    figure.savefig(arguments.out / "route_cross_correlation.png", dpi=100, bbox_inches="tight")
    stamped.tables.write_table(rows, path=arguments.out / "route_cross_correlation.tsv")

    def at_segments(condition: str) -> list[int]:
        """The whole-segment lags of ``EXPECTED_LAGS`` at which the condition has a positive peak."""
        matched = [
            expected
            for expected in EXPECTED_LAGS
            if any(abs(lag - expected) <= LAG_TOLERANCE and value > 0 for lag, value in peaks[condition])
        ]
        return matched

    matched = {condition: at_segments(condition) for condition in REPORTED}
    supported = all(len(matched[condition]) == 4 for condition in ("real", "imagined"))
    claims["lateral-peaks"] = stamped.claims.test_claim(
        statement="Cross-correlations between theta-range dynamics and route layout revealed four lateral peaks at multiples of the segment length.",
        location=LOCATION,
        text="; ".join(
            f"{REPORTED[condition]['label']}: peaks at {len(matched[condition])} of the 4 lags of one and two segments"
            for condition in REPORTED
        ),
        test={
            "name": "local maxima of the cross-correlogram within 0.15 segments of lags -2, -1, 1 and 2 segments",
            "peaks_lag_segments_and_value": {
                condition: [[round(lag, 2), round(value, 2)] for lag, value in found]
                for condition, found in peaks.items()
            },
        },
        supported=supported,
        reported={"text": "four lateral peaks at multiples of the segment length"},
        criterion=(
            "Qualitatively reproduced if the cross-correlograms of real-world and of imagined navigation each "
            "have a positive local maximum within 0.15 segments of each of the lags -2, -1, 1 and 2 segments. The "
            "paper gives no number."
        ),
        outcome=stamped.claims.grade(reproduced=False, qualitatively=supported),
        evidence=(
            "Local maxima at least half a segment apart, in the cross-correlograms of the figure. One segment is "
            f"{figures.segment_samples} samples."
        ),
    )
    stamped.claims.write_claims(
        out=arguments.out, capsule=CAPSULE, claims=claims, assets=stamped.dandiset.read_manifest(arguments.manifest)
    )


if __name__ == "__main__":
    main()
