"""
Fig. 1K: the time from the start of the closest inspiration to the minimum of the hand-nose distance.

The paper: "The median dt was extremely small, with inspiration onset leading the kinematic minimum by only ~3 ms
on average (2.7 ms, calculated as the median of the overall average distribution; 3.4 +/- 3.2 ms, calculated as the
mean +/- SD for n = 6 mice)."
"""

import numpy

import foodsniff.analyses
import foodsniff.capsule
import foodsniff.claims
import foodsniff.dandiset
import foodsniff.kinematics
import foodsniff.statistics

CAPSULE = "fig1k-latency-median"
LOCATION = 'Results, "Food sniff kinematics synchronize with a single inhalation"; Fig. 1K'
FRAME_MS = 1000 / 300


def main() -> None:
    arguments = foodsniff.capsule.arguments()
    recordings = foodsniff.capsule.load(arguments.manifest)

    rows = foodsniff.capsule.latency_table(recordings)
    foodsniff.capsule.write_table(rows, path=arguments.out / "latencies.tsv")

    subjects = numpy.array([row["subject"] for row in rows])
    delays = numpy.array([row["latency_ms"] for row in rows])
    median, _ = foodsniff.analyses.subject_averaged(delays, subjects=subjects)
    mice = foodsniff.analyses.per_subject(delays, subjects=subjects)
    mean, deviation = foodsniff.statistics.mean_and_deviation([mouse["median"] for mouse in mice.values()])
    everything = {"events": len(rows), "median_ms": median, "mice_mean_ms": mean, "mice_sd_ms": deviation, "mice": mice}

    def grade(value: float, /, *, reported: float) -> str:
        if foodsniff.claims.within(value=value, reported=reported, tolerance=FRAME_MS):
            return "reproduced"
        return "qualitatively reproduced" if 0 < value < 3 * FRAME_MS else "not reproduced"

    criterion = (
        "Reproduced if within one video frame (3.3 ms) of the reported value, which the paper names as the limit of "
        "this estimate. Qualitatively reproduced if inspiration still leads the kinematic minimum by less than "
        "three frames (10 ms)."
    )
    evidence = (
        f"{everything['events']} food sniffs of {len(mice)} mice with a pellet in hand, detected by the authors' published "
        "code inside the food-handling window they set for each video, each paired with the closest inspiration "
        "start (foodsniff.capsule.latency_table). The time of a food sniff is the frame before the minimum of the "
        "hand-nose distance, as in the authors' table, which is 3.3 ms before the minimum itself."
    )
    claims = {
        "median-latency": foodsniff.claims.number_claim(
            statement="Inspiration onset leads the minimum of the hand-nose distance by only ~3 ms: 2.7 ms, calculated as the median of the overall average distribution.",
            location=LOCATION,
            value=round(everything["median_ms"], 2),
            text=f"{everything['median_ms']:.1f} ms",
            unit="ms",
            reported={"value": 2.7, "unit": "ms", "n": "6 mice"},
            criterion=criterion,
            outcome=grade(everything["median_ms"], reported=2.7),
            evidence=evidence,
            detail=everything,
        ),
        "mean-of-mouse-medians": foodsniff.claims.number_claim(
            statement="The time difference is 3.4 +/- 3.2 ms, calculated as the mean +/- SD for n = 6 mice.",
            location=LOCATION,
            value=round(everything["mice_mean_ms"], 2),
            text=f"{everything['mice_mean_ms']:.1f} ± {everything['mice_sd_ms']:.1f} ms",
            unit="ms",
            reported={"value": 3.4, "sd": 3.2, "unit": "ms", "n": "6 mice"},
            criterion=criterion,
            outcome=grade(everything["mice_mean_ms"], reported=3.4),
            evidence=evidence,
            detail={"sd_ms": round(everything["mice_sd_ms"], 2)},
        ),
    }
    foodsniff.claims.write_claims(
        out=arguments.out, capsule=CAPSULE, claims=claims, assets=foodsniff.dandiset.read_manifest(arguments.manifest)
    )


if __name__ == "__main__":
    main()
