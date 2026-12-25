"""
Fig. 1K from the authors' own table, and how much of that table the Dandiset regenerates.

The authors' deposit (Zenodo 10.5281/zenodo.18634310) holds ``sniff_df_P_6mice.pkl``, the 344 food sniffs behind
Fig. 1 with their inspiration starts, and ``HN_d_interped_all_P.npy``, the hand-nose distance around each. This
capsule recomputes the paper's numbers from that table, and then asks of each event whether the authors' published
code, run on the NWB files of the Dandiset, finds the same inspiration start, the same food sniff, and the same
distance trace.
"""

import io

import numpy

import foodsniff.analyses
import foodsniff.capsule
import foodsniff.claims
import foodsniff.dandiset
import foodsniff.kinematics
import foodsniff.statistics
import foodsniff.zenodo

CAPSULE = "fig1k-deposit-agreement"
LOCATION = 'Results, "Food sniff kinematics synchronize with a single inhalation"; Fig. 1K'
SAME_SAMPLE_S = 0.0005
TRACE_SPAN = slice(8500, 11500)
TRACE_RATE = 10000.0


def main() -> None:
    arguments = foodsniff.capsule.arguments()
    published = foodsniff.capsule.published_fig1_events()
    subjects = numpy.array([event["subject"] for event in published])
    sniff = numpy.array([float(event["sniff_time_s"]) for event in published])
    inspiration = numpy.array([float(event["inspiration_start_s"]) for event in published])
    delays = 1000 * (sniff - inspiration)
    mice = foodsniff.analyses.per_subject(delays, subjects=subjects)
    median_mean, median_sd = foodsniff.statistics.mean_and_deviation([mouse["median"] for mouse in mice.values()])
    spread_mean, spread_sd = foodsniff.statistics.mean_and_deviation([mouse["mad"] for mouse in mice.values()])

    recordings = {recording.row["path"]: recording for recording in foodsniff.capsule.load(arguments.manifest)}
    archive = foodsniff.zenodo.fetch_archive()
    traces = numpy.load(io.BytesIO(archive.read("source_data/HN_d_interped_all_P.npy")))
    offsets = (numpy.arange(traces.shape[1])[TRACE_SPAN] - traces.shape[1] // 2) / TRACE_RATE
    rows = []
    for index, event in enumerate(published):
        recording = recordings[event["path"]]
        times = recording.session.pose_times
        distance = foodsniff.kinematics.raw_distance(recording.session.pose)
        mine = numpy.interp(sniff[index] + offsets, times, distance)
        theirs = traces[index, TRACE_SPAN]
        rows.append(
            {
                "subject": event["subject"],
                "path": event["path"],
                "published_sniff_time_s": sniff[index],
                "published_inspiration_start_s": inspiration[index],
                "nearest_ported_inspiration_s": float(
                    numpy.abs(recording.breaths.inspiration_start - inspiration[index]).min()
                ),
                "nearest_ported_sniff_s": (
                    float(numpy.abs(recording.sniffs.time - sniff[index]).min())
                    if len(recording.sniffs)
                    else float("nan")
                ),
                "trace_correlation": float(numpy.corrcoef(mine, theirs)[0, 1]),
            }
        )
    foodsniff.capsule.write_table(rows, path=arguments.out / "events.tsv")
    same_breath = sum(row["nearest_ported_inspiration_s"] < SAME_SAMPLE_S for row in rows)
    same_sniff = sum(row["nearest_ported_sniff_s"] < SAME_SAMPLE_S for row in rows)
    same_trace = sum(row["trace_correlation"] > 0.99 for row in rows)
    total = len(rows)

    source = "The authors' table sniff_df_P_6mice.pkl, through annotations/published_fig1_events.tsv."
    exact = "Reproduced if equal to the reported value at its reported precision."
    claims = {
        "table-events-per-mouse": foodsniff.claims.number_claim(
            statement="The mice contributed 15 to 155 events each, 57.3 on average.",
            location=LOCATION,
            value=round(total / len(mice), 1),
            text=f"{min(mouse['n'] for mouse in mice.values())} to {max(mouse['n'] for mouse in mice.values())}, mean {total / len(mice):.1f}",
            unit="events per mouse",
            reported={"minimum": 15, "maximum": 155, "mean": 57.3, "unit": "events per mouse"},
            criterion=exact,
            outcome=foodsniff.claims.grade(
                reproduced=(
                    min(mouse["n"] for mouse in mice.values()),
                    max(mouse["n"] for mouse in mice.values()),
                    round(total / len(mice), 1),
                )
                == (15, 155, 57.3),
                qualitatively=False,
            ),
            evidence=source,
        ),
        "table-mean-of-mouse-medians": foodsniff.claims.number_claim(
            statement="The time difference is 3.4 +/- 3.2 ms, calculated as the mean +/- SD for n = 6 mice.",
            location=LOCATION,
            value=round(median_mean, 2),
            text=f"{median_mean:.1f} ± {median_sd:.1f} ms",
            unit="ms",
            reported={"value": 3.4, "sd": 3.2, "unit": "ms", "n": "6 mice"},
            criterion=exact,
            outcome=foodsniff.claims.grade(
                reproduced=(round(median_mean, 1), round(median_sd, 1)) == (3.4, 3.2), qualitatively=False
            ),
            evidence=source,
            detail={"mice": mice},
        ),
        "table-mean-of-mouse-mads": foodsniff.claims.number_claim(
            statement="The median absolute deviation is 4.9 +/- 2.0 ms, as the mean +/- SD of individual mice.",
            location=LOCATION,
            value=round(spread_mean, 2),
            text=f"{spread_mean:.1f} ± {spread_sd:.1f} ms",
            unit="ms",
            reported={"value": 4.9, "sd": 2.0, "unit": "ms", "n": "6 mice"},
            criterion=exact,
            outcome=foodsniff.claims.grade(
                reproduced=(round(spread_mean, 1), round(spread_sd, 1)) == (4.9, 2.0), qualitatively=False
            ),
            evidence=source,
        ),
    }
    checks = {
        "dandiset-holds-the-analysed-pose": (
            "The hand-nose distance around each published food sniff is the one the Dandiset's pose estimation gives.",
            same_trace,
            "correlation above 0.99 between the authors' saved trace and the distance from the NWB file's keypoints N0, L3b, L4b, R3b and R4b, over 150 ms either side of the food sniff",
        ),
        "published-code-regenerates-inspirations": (
            "The authors' published breath detection, run on the Dandiset, finds the inspiration start of each published food sniff.",
            same_breath,
            "an inspiration start within 0.5 ms of the published one",
        ),
        "published-code-regenerates-food-sniffs": (
            "The authors' published food sniff detection, run on the Dandiset, finds each published food sniff.",
            same_sniff,
            "a food sniff within 0.5 ms of the published one, with the parameters of the published example notebook and the food-handling window of each video",
        ),
    }
    for key, (statement, count, rule) in checks.items():
        share = count / total
        claims[key] = foodsniff.claims.test_claim(
            statement=statement,
            location="Data, code, and materials availability",
            text=f"{count} of {total}",
            test={
                "name": f"Share of the {total} published food sniffs with {rule}",
                "criterion": "at least 95 %",
                "count": count,
                "share": round(share, 3),
            },
            supported=share >= 0.95,
            reported={
                "text": "All data and code needed to evaluate and reproduce the results are present in the paper, the Dandiset and the Zenodo deposit."
            },
            criterion="Reproduced if at least 95 % of the published events are regenerated. Qualitatively reproduced if at least half are.",
            outcome=foodsniff.claims.grade(reproduced=share >= 0.95, qualitatively=share >= 0.5),
            evidence="events.tsv holds every published event with its nearest regenerated inspiration and food sniff.",
        )
    foodsniff.claims.write_claims(
        out=arguments.out, capsule=CAPSULE, claims=claims, assets=foodsniff.dandiset.read_manifest(arguments.manifest)
    )


if __name__ == "__main__":
    main()
