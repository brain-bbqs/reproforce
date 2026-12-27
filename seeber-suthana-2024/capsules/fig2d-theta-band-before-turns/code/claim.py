"""
Fig. 2d: the average time-frequency activity aligned to all turns.

The paper: "Average time-frequency (TF) activity aligned with all turns confirms the engagement and the temporal
relationship of theta activity preceding turns (time = 0)."
"""

import numpy

import navigation.nwb
import stamped.claims
import stamped.dandiset
import stamped.tables

CAPSULE = "fig2d-theta-band-before-turns"
LOCATION = 'Results, "Theta dynamics during real-world navigation"; Fig. 2d'
THETA_HZ = (3.0, 12.0)


def main() -> None:
    arguments = stamped.tables.arguments()
    figures = navigation.nwb.load(arguments.manifest)
    turns = figures.turns

    row, column = numpy.unravel_index(numpy.argmax(turns.time_frequency), turns.time_frequency.shape)
    peak_time, peak_frequency = float(turns.time[row]), float(turns.frequency[column])
    before = turns.time < 0
    profile = turns.time_frequency[before].mean(axis=0)
    stamped.tables.write_table(
        [
            {"frequency_hz": float(frequency), "mean_before_turn_z": float(value)}
            for frequency, value in zip(turns.frequency, profile)
        ],
        path=arguments.out / "frequency_profile_before_turns.tsv",
    )

    in_band = THETA_HZ[0] <= peak_frequency <= THETA_HZ[1]
    supported = in_band and peak_time < 0
    claims = {
        "theta-band-before-turns": stamped.claims.test_claim(
            statement="Time-frequency activity aligned with all turns shows theta activity preceding turns.",
            location=LOCATION,
            text=f"largest activity at {peak_frequency:.1f} Hz, {-peak_time:.2f} s before the turn",
            test={
                "name": "time and frequency of the largest value of the group mean time-frequency activity, 1 to 84 Hz, from 3 s before to 1 s after a turn",
                "peak_frequency_hz": round(peak_frequency, 2),
                "peak_time_s": round(peak_time, 3),
                "peak_z": round(float(turns.time_frequency[row, column]), 3),
                "theta_band_hz": list(THETA_HZ),
            },
            supported=supported,
            reported={"text": "theta activity precedes turns, cluster-based permutation test P < 0.001"},
            criterion=(
                "Qualitatively reproduced if the largest value of the map lies within the paper's theta range of "
                "3 to 12 Hz and before the turn. The cluster-based permutation test (P < 0.001) needs the "
                "activity of each channel, which the Dandiset does not hold, so the claim cannot be more than "
                "qualitatively reproduced."
            ),
            outcome=stamped.claims.grade(reproduced=False, qualitatively=supported),
            evidence=(
                "The file holds the group mean map of 1,001 time points by 65 frequencies. The description of "
                "its series names the unit z and the metric power."
            ),
        )
    }
    stamped.claims.write_claims(
        out=arguments.out, capsule=CAPSULE, claims=claims, assets=stamped.dandiset.read_manifest(arguments.manifest)
    )


if __name__ == "__main__":
    main()
