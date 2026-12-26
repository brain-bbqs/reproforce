"""
Fig. 2c: theta of the left anterior hippocampus along the routes.

The paper: "We observed an increase in MTL amplitudes within the theta-frequency range, most pronounced at
upcoming turns just before the completion of a linear segment within a walking route (Fig. 2b-d)."
"""

import numpy

import navigation.nwb
import navigation.statistics
import stamped.claims
import stamped.dandiset
import stamped.tables

CAPSULE = "fig2c-theta-before-turns"
LOCATION = 'Results, "Theta dynamics during real-world navigation"; Fig. 2c'
WINDOW_S = 1.0


def turn_samples(figures: navigation.nwb.Figures, /, *, direction: str) -> list[int]:
    """The sample at which the group mean walk passes closest to each of the four turns of the instructed route."""
    walks = [figures.average_walks[(subject["subject"], direction)] for subject in figures.subjects]
    mean = numpy.mean(walks, axis=0)
    corners = figures.instructed_routes[direction][1:5]
    samples = [int(numpy.argmin(numpy.linalg.norm(mean - corner, axis=1))) for corner in corners]
    return samples


def main() -> None:
    arguments = stamped.tables.arguments()
    figures = navigation.nwb.load(arguments.manifest)
    window = int(WINDOW_S * navigation.nwb.RATE)

    rows = []
    before_mean = {}
    probabilities = {}
    for direction in navigation.nwb.DIRECTIONS:
        theta = figures.hippocampal_theta[direction]
        turns = turn_samples(figures, direction=direction)
        mask = numpy.zeros(len(theta), dtype=bool)
        for number, turn in enumerate(turns, start=1):
            mask[turn - window : turn] = True
            rows.append(
                {
                    "direction": direction,
                    "turn": number,
                    "turn_sample": turn,
                    "turn_time_s": turn / navigation.nwb.RATE,
                    "theta_before_z": float(theta[turn - window : turn].mean()),
                    "theta_after_z": float(theta[turn : turn + window].mean()),
                }
            )
        before_mean[direction] = float(theta[mask].mean())
        # The same windows placed at every circular shift along the route.
        spectrum = numpy.conj(numpy.fft.rfft(mask.astype(float))) * numpy.fft.rfft(theta)
        shifted = numpy.fft.irfft(spectrum, n=len(theta)) / mask.sum()
        probabilities[direction] = float(numpy.mean(shifted >= shifted[0] - 1e-12))
    stamped.tables.write_table(rows, path=arguments.out / "theta_around_turns.tsv")

    positive = sum(row["theta_before_z"] > 0 for row in rows)
    supported = all(value > 0 for value in before_mean.values()) and all(p < 0.05 for p in probabilities.values())
    claims = {
        "theta-before-turns": stamped.claims.test_claim(
            statement="MTL amplitudes within the theta-frequency range increase, most pronounced at upcoming turns just before the completion of a linear segment.",
            location=LOCATION,
            text=(
                f"{before_mean['left']:.2f} z (left route) and {before_mean['right']:.2f} z (right route) in the "
                f"second before turns; above the route mean before {positive} of {len(rows)} turns"
            ),
            test={
                "name": "mean theta in the second before the four turns, against the same windows at every circular shift along the route",
                "mean_before_turns_z": {key: round(value, 3) for key, value in before_mean.items()},
                "p": {key: round(value, 4) for key, value in probabilities.items()},
                "turns_above_route_mean": positive,
                "turns": len(rows),
            },
            supported=supported,
            reported={"text": "theta increases before turns"},
            criterion=(
                "The paper gives no number for this panel. Qualitatively reproduced if, on both routes, the mean "
                "z-scored theta in the second before the turns is above the route mean (zero) and exceeds that of "
                "the same windows at 95% of the circular shifts. Not reproduced otherwise."
            ),
            outcome=stamped.claims.grade(reproduced=False, qualitatively=supported),
            evidence=(
                "The file holds the group mean theta of one left anterior hippocampal channel a participant along "
                "each route, and no turn times. A turn is taken as the sample at which the group mean walk passes "
                "closest to a corner of the instructed route. The file holds no single channel or trial, so the "
                "test is over time points of one average, not over participants."
            ),
        )
    }
    stamped.claims.write_claims(
        out=arguments.out, capsule=CAPSULE, claims=claims, assets=stamped.dandiset.read_manifest(arguments.manifest)
    )


if __name__ == "__main__":
    main()
