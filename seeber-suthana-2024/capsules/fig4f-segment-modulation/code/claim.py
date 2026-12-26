"""
Fig. 4f: theta as a function of relative position within a segment, for all 18 channels.

The paper: "After adjusting for variations in segment lengths, we found that theta-range amplitudes were
consistently similar at corresponding relative positions within each segment (Fig. 4e). However, distinct
recording electrodes exhibited peak activations at slightly varying positions within a route segment (Fig. 4f)."
And the caption: "the timing of theta dynamics varied across channels, roughly following a cosine or -sine wave
pattern (white lines)."
"""

import numpy

import navigation.nwb
import navigation.statistics as statistics
import stamped.claims
import stamped.dandiset
import stamped.tables

CAPSULE = "fig4f-segment-modulation"
LOCATION = 'Results, "Reconstructing imagined positions"; Fig. 4f'


def main() -> None:
    arguments = stamped.tables.arguments()
    figures = navigation.nwb.load(arguments.manifest)
    # The last position repeats the first (0 and 2 pi), so it is left out of the fit.
    position = figures.segment_position[:-1]
    theta = figures.segment_theta[:-1]

    design = numpy.column_stack([numpy.cos(position), -numpy.sin(position), numpy.ones_like(position)])
    rows = []
    for index, electrode in enumerate(figures.electrodes):
        weights, *_ = numpy.linalg.lstsq(design, theta[:, index], rcond=None)
        residual = theta[:, index] - design @ weights
        explained = 1 - numpy.sum(residual**2) / numpy.sum((theta[:, index] - theta[:, index].mean()) ** 2)
        # cos(p) * a - sin(p) * b peaks where p = atan2(-b, a).
        preferred = float(numpy.mod(numpy.arctan2(-weights[1], weights[0]), 2 * numpy.pi))
        rows.append(
            {
                **electrode,
                "cosine_weight": float(weights[0]),
                "minus_sine_weight": float(weights[1]),
                "variance_explained": float(explained),
                "preferred_position_percent": preferred / (2 * numpy.pi) * 100,
                "peak_position_percent": float(position[numpy.argmax(theta[:, index])] / (2 * numpy.pi) * 100),
            }
        )
    stamped.tables.write_table(rows, path=arguments.out / "segment_modulation.tsv")

    explained = numpy.array([row["variance_explained"] for row in rows])
    preferred = numpy.array([row["preferred_position_percent"] for row in rows]) / 100 * 2 * numpy.pi
    direction, length = statistics.circular_mean(preferred)
    count = len(rows)
    rayleigh = float(numpy.exp(-count * length**2))  # first-order approximation of the Rayleigh test
    spread = float(numpy.degrees(numpy.sqrt(-2 * numpy.log(length))))
    half = int(numpy.sum(explained >= 0.5))
    mean_position = float(numpy.mod(direction, 2 * numpy.pi) / (2 * numpy.pi) * 100)
    claims = {
        "sinusoidal-modulation": stamped.claims.test_claim(
            statement="Theta dynamics as a function of relative position within a segment roughly follow a cosine or -sine wave pattern.",
            location=LOCATION,
            text=f"a cosine and a -sine explain a median {numpy.median(explained) * 100:.0f}% of a channel's modulation, and at least half of it in {half} of {count} channels",
            test={
                "name": "variance of each channel's theta over relative position that the first harmonic explains",
                "median_variance_explained": round(float(numpy.median(explained)), 3),
                "channels_at_least_half": half,
                "channels": count,
            },
            supported=bool(numpy.median(explained) >= 0.5),
            reported={"text": "roughly following a cosine or -sine wave pattern"},
            criterion=(
                "The paper gives no number. Qualitatively reproduced if a cosine and a -sine of relative position "
                "together explain at least half of the modulation in the median channel."
            ),
            outcome=stamped.claims.grade(reproduced=False, qualitatively=bool(numpy.median(explained) >= 0.5)),
            evidence="The file holds theta at 181 relative positions of a segment for each of the 18 channels.",
        ),
        "varying-peak-positions": stamped.claims.test_claim(
            statement="Distinct recording electrodes exhibited peak activations at slightly varying positions within a route segment.",
            location=LOCATION,
            text=f"preferred positions centre on {mean_position:.0f}% of a segment with a circular SD of {spread:.0f} degrees; Rayleigh P = {rayleigh:.2g}",
            test={
                "name": "Rayleigh test that the channels' preferred positions are not uniform around the segment, and their circular spread",
                "mean_preferred_position_percent": round(mean_position, 1),
                "resultant_length": round(length, 3),
                "circular_sd_degrees": round(spread, 1),
                "p": rayleigh,
            },
            supported=bool(rayleigh < 0.05 and spread > 0),
            reported={"text": "peaks at slightly varying positions"},
            criterion=(
                "The paper gives no number. Qualitatively reproduced if the preferred positions of the channels "
                "differ and yet concentrate around one position of the segment (Rayleigh test at 0.05)."
            ),
            outcome=stamped.claims.grade(reproduced=False, qualitatively=bool(rayleigh < 0.05 and spread > 0)),
            evidence=(
                "A channel's preferred position is the phase of the cosine and -sine fitted to its modulation. "
                "Position 100% is the turn that ends a segment."
            ),
        ),
    }
    stamped.claims.write_claims(
        out=arguments.out, capsule=CAPSULE, claims=claims, assets=stamped.dandiset.read_manifest(arguments.manifest)
    )


if __name__ == "__main__":
    main()
