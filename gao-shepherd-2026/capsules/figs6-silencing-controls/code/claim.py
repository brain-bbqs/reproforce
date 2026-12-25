"""
Fig. S6: photostimulation in littermate controls, and over forelimb primary motor cortex.

The paper: "Photostimulation in littermate controls showed no effect (fig. S6). Exploring other cortical areas, we
also found no effect of silencing the forelimb region of primary motor cortex (M1) (fig. S6)."
"""

import numpy

import foodsniff.capsule
import foodsniff.claims
import foodsniff.dandiset

CAPSULE = "figs6-silencing-controls"
LOCATION = 'Results, "Motor cortex silencing blocks food sniffs"; fig. S6'
GROUPS = {"VGAT-control": "littermate controls", "VGAT-M1": "primary motor cortex"}


def main() -> None:
    arguments = foodsniff.capsule.arguments()
    recordings = foodsniff.capsule.load(arguments.manifest, breaths=False)
    rows = foodsniff.capsule.laser_rate_table(recordings)
    foodsniff.capsule.write_table(rows, path=arguments.out / "rates.tsv")
    without_laser = sorted({recording.subject for recording in recordings if recording.session.laser is None})

    claims = {}
    for cohort, label in GROUPS.items():
        mice = [row for row in rows if row["cohort"] == cohort]
        ratios = numpy.array([row["on_rate_per_min"] / row["off_rate_per_min"] for row in mice])
        unaffected = bool(len(mice) > 0 and numpy.all(ratios > 0.5))
        missing = [subject for subject in without_laser if foodsniff.capsule.sessions.cohort_of(subject) == cohort]
        evidence = (
            f"{len(mice)} mice of this group have the laser channel in the Dandiset"
            + (
                f"; {', '.join(missing)} has pose estimation only, with no DigitalInput, so its trains are unknown"
                if missing
                else ""
            )
            + ". Rates as in the capsule fig6j-m2-silencing. With so few mice there is no test across mice."
        )
        claims[f"no-effect-{label.replace(' ', '-')}"] = foodsniff.claims.test_claim(
            statement=f"Photostimulation has no effect on food sniffs in {label}.",
            location=LOCATION,
            text=", ".join(
                f"{row['subject']} {row['off_rate_per_min']:.0f} to {row['on_rate_per_min']:.0f} events/min"
                for row in mice
            ),
            test={
                "name": "Ratio of the food sniff rate during photostimulation to the rate in the 2 s around it, per mouse",
                "criterion": "the ratio is above 0.5 in every mouse, where the mice of fig6j-m2-silencing are reported to fall to about 0.1",
                "ratios": {row["subject"]: round(float(ratio), 2) for row, ratio in zip(mice, ratios)},
                "n": len(mice),
            },
            supported=unaffected,
            reported={"text": "no effect", "n": "3 mice per group in the Dandiset"},
            criterion="Qualitatively reproduced if the test supports the statement, since the paper gives no number to match.",
            outcome=foodsniff.claims.grade(reproduced=False, qualitatively=unaffected),
            evidence=evidence,
        )
    foodsniff.claims.write_claims(
        out=arguments.out, capsule=CAPSULE, claims=claims, assets=foodsniff.dandiset.read_manifest(arguments.manifest)
    )


if __name__ == "__main__":
    main()
