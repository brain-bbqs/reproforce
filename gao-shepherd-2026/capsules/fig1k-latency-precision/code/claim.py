"""
Fig. 1K and fig. S1: how narrowly the latency from inspiration to food sniff is distributed.

The paper: "dt values were extremely narrowly distributed, with a median absolute deviation (m.a.d.) of only ~6 ms
(6.2 ms, calculated from the overall average distribution; 4.9 +/- 2.0 ms calculated as the mean +/- SD of
individual mice), a value far smaller than expected by chance".
"""

import numpy

import foodsniff.analyses
import foodsniff.capsule
import foodsniff.claims
import foodsniff.dandiset
import foodsniff.statistics

CAPSULE = "fig1k-latency-precision"
LOCATION = 'Results, "Food sniff kinematics synchronize with a single inhalation"; Fig. 1K and fig. S1'
FRAME_MS = 1000 / 300
REPEATS = 10000
SEED = 0


def main() -> None:
    arguments = foodsniff.capsule.arguments()
    recordings = foodsniff.capsule.load(arguments.manifest)
    rows = foodsniff.capsule.latency_table(recordings)
    foodsniff.capsule.write_table(rows, path=arguments.out / "latencies.tsv")
    subjects = numpy.array([row["subject"] for row in rows])
    delays = numpy.array([row["latency_ms"] for row in rows])
    _, deviation = foodsniff.analyses.subject_averaged(delays, subjects=subjects)
    mice = foodsniff.analyses.per_subject(delays, subjects=subjects)
    mean, spread = foodsniff.statistics.mean_and_deviation([mouse["mad"] for mouse in mice.values()])
    everything = {"events": len(rows), "mad_ms": deviation, "mice_mean_ms": mean, "mice_sd_ms": spread, "mice": mice}

    by_path = {recording.row["path"]: recording for recording in recordings}
    paths = sorted({row["path"] for row in rows})
    sham = 1000 * foodsniff.analyses.sham_deviations(
        sniff_times=[numpy.array([row["sniff_time_s"] for row in rows if row["path"] == path]) for path in paths],
        inspiration_starts=[by_path[path].breaths.inspiration_start for path in paths],
        repeats=REPEATS,
        seed=SEED,
    )
    pooled = foodsniff.statistics.median_absolute_deviation(delays)
    share_below = float(numpy.mean(sham <= pooled))
    chance = {
        "name": "Food sniffs moved to a uniformly random time within the breathing cycle they occurred in",
        "criterion": "the observed pooled m.a.d. is below every one of the sham m.a.d.",
        "observed_pooled_mad_ms": round(pooled, 2),
        "sham_mad_ms_median": round(float(numpy.median(sham)), 2),
        "sham_mad_ms_minimum": round(float(sham.min()), 2),
        "share_of_shams_at_or_below_observed": share_below,
        "repeats": REPEATS,
        "seed": SEED,
    }

    def grade(value: float, /, *, reported: float) -> str:
        return foodsniff.claims.grade(
            reproduced=foodsniff.claims.within(value=value, reported=reported, tolerance=FRAME_MS),
            qualitatively=share_below == 0,
        )

    criterion = (
        "Reproduced if within one video frame (3.3 ms) of the reported value. Qualitatively reproduced if the "
        "observed deviation is still below that of every sham data set."
    )
    evidence = (
        f"{everything['events']} food sniffs of {len(mice)} mice with a pellet in hand, paired as in the capsule "
        "fig1k-latency-median."
    )
    reported_chance = {"text": "far smaller than expected by chance", "repeats": 1000000}
    claims = {
        "mad-latency": foodsniff.claims.number_claim(
            statement="The latency has a median absolute deviation of 6.2 ms, calculated from the overall average distribution.",
            location=LOCATION,
            value=round(everything["mad_ms"], 2),
            text=f"{everything['mad_ms']:.1f} ms",
            unit="ms",
            reported={"value": 6.2, "unit": "ms", "n": "6 mice"},
            criterion=criterion,
            outcome=grade(everything["mad_ms"], reported=6.2),
            evidence=evidence,
            detail=everything,
        ),
        "mean-of-mouse-mads": foodsniff.claims.number_claim(
            statement="The median absolute deviation is 4.9 +/- 2.0 ms, as the mean +/- SD of individual mice.",
            location=LOCATION,
            value=round(everything["mice_mean_ms"], 2),
            text=f"{everything['mice_mean_ms']:.1f} ± {everything['mice_sd_ms']:.1f} ms",
            unit="ms",
            reported={"value": 4.9, "sd": 2.0, "unit": "ms", "n": "6 mice"},
            criterion=criterion,
            outcome=grade(everything["mice_mean_ms"], reported=4.9),
            evidence=evidence,
            detail={"sd_ms": round(everything["mice_sd_ms"], 2)},
        ),
        "narrower-than-chance": foodsniff.claims.test_claim(
            statement="The latency is far more narrowly distributed than expected by chance.",
            location=LOCATION,
            text=f"{pooled:.1f} ms against {numpy.median(sham):.1f} ms",
            test=chance,
            supported=share_below == 0,
            reported=reported_chance,
            criterion="Reproduced if the test supports the statement.",
            outcome=foodsniff.claims.grade(reproduced=share_below == 0, qualitatively=False),
            evidence="foodsniff.analyses.sham_deviations, after the paper's Analyses of timing and phase locking.",
        ),
    }
    foodsniff.claims.write_claims(
        out=arguments.out, capsule=CAPSULE, claims=claims, assets=foodsniff.dandiset.read_manifest(arguments.manifest)
    )


if __name__ == "__main__":
    main()
