"""
The sample behind Fig. 1: how many mice, and how many food sniffs each.

The paper: "we monitored hungry mice as they handled and consumed food items (n = 6 mice; range of 15 to 155 and
mean of 57.3 food-handling events per mouse)".
"""

import collections

import numpy

import foodsniff.capsule
import foodsniff.claims
import foodsniff.dandiset

CAPSULE = "fig1-food-sniff-sample"
LOCATION = 'Results, "Food sniff kinematics synchronize with a single inhalation"; Fig. 1H to 1J'


def main() -> None:
    arguments = foodsniff.capsule.arguments()
    recordings = foodsniff.capsule.load(arguments.manifest)
    events = foodsniff.capsule.latency_table(recordings)
    rows = [
        {
            "subject": recording.subject,
            "session": recording.name,
            "identifier": recording.session.identifier,
            "food": recording.food,
            "window_start_s": recording.window[0],
            "window_end_s": recording.window[1],
            "food_sniffs": len(recording.sniffs),
            "pellet_food_sniffs": sum(event["path"] == recording.row["path"] for event in events),
            "breaths": len(recording.breaths) if recording.breaths is not None else 0,
        }
        for recording in recordings
        if recording.sniffs is not None
    ]
    foodsniff.capsule.write_table(rows, path=arguments.out / "sessions.tsv")

    counts: dict[str, int] = {}
    for row in rows:
        counts[row["subject"]] = counts.get(row["subject"], 0) + row["pellet_food_sniffs"]
    values = numpy.array(list(counts.values()))
    mean = float(values.mean())
    published = collections.Counter(event["subject"] for event in foodsniff.capsule.published_fig1_events())
    evidence = (
        f"Food sniffs with a pellet in hand in the {len(rows)} sessions of the six mice labelled msn, detected by the "
        "authors' published code (foodsniff.kinematics) inside the food-handling window they set for each video "
        "(annotations/handling_windows.tsv): "
        + ", ".join(f"{subject} {count}" for subject, count in counts.items())
        + ". The authors' own table of these events holds "
        + ", ".join(f"{subject} {published[subject]}" for subject in counts)
        + "."
    )
    claims = {
        "mice": foodsniff.claims.number_claim(
            statement="Six mice were recorded with a thermistor while handling food.",
            location=LOCATION,
            value=len(counts),
            text=str(len(counts)),
            unit="mice",
            reported={"value": 6, "unit": "mice"},
            criterion="Reproduced if the Dandiset holds thermistor and pose recordings of the same number of mice.",
            outcome=foodsniff.claims.grade(reproduced=len(counts) == 6, qualitatively=False),
            evidence=evidence,
        ),
        "events-per-mouse": foodsniff.claims.number_claim(
            statement="The mice contributed 15 to 155 events each, 57.3 on average.",
            location=LOCATION,
            value=round(mean, 1),
            text=f"{values.min()} to {values.max()}, mean {mean:.1f}",
            unit="events per mouse",
            reported={"minimum": 15, "maximum": 155, "mean": 57.3, "unit": "events per mouse"},
            criterion=(
                "Reproduced if the minimum, maximum and mean are each within 10 % of the reported ones. "
                "Qualitatively reproduced if the mean is within a factor of two."
            ),
            outcome=foodsniff.claims.grade(
                reproduced=all(
                    abs(found - reported) <= 0.1 * reported
                    for found, reported in ((values.min(), 15), (values.max(), 155), (mean, 57.3))
                ),
                qualitatively=57.3 / 2 <= mean <= 57.3 * 2,
            ),
            evidence=evidence,
            detail={"events": counts},
        ),
    }
    foodsniff.claims.write_claims(
        out=arguments.out, capsule=CAPSULE, claims=claims, assets=foodsniff.dandiset.read_manifest(arguments.manifest)
    )


if __name__ == "__main__":
    main()
