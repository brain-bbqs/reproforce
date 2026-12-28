"""
Fig. S5: breathing after olfactory bulb photostimulation in mice expressing ChR2 or GFP.

The paper: "In GFP-injected control mice (n = 3), short trains of light pulses did not evoke any responses either
during or between feeding bouts. In ChR2-injected mice (n = 3), photostimulation was able to evoke a transient
increase in breathing rate when mice were not actively handling food, such as between feeding bouts."
"""

import numpy
import scipy.stats

import foodsniff.analyses
import foodsniff.capsule
import foodsniff.claims
import foodsniff.dandiset

CAPSULE = "figs5-ob-stimulation"
LOCATION = 'Results, "Food sniffs are largely unaffected by olfactory manipulations"; fig. S5'
WINDOW_S = 1.0
GROUPS = {"olfactory-bulb-ChR2": "ChR2", "olfactory-bulb-GFP": "GFP"}


def main() -> None:
    arguments = foodsniff.capsule.arguments()
    recordings = foodsniff.capsule.load(arguments.manifest, sniffs=False, annotated_only=False)
    trains = []
    for recording in recordings:
        session = recording.session
        if recording.breaths is None or session.laser is None:
            continue
        starts = recording.breaths.inspiration_start
        duration = len(session.thermistor) / session.analog_rate
        for start, stop in foodsniff.analyses.laser_trains(session.laser, rate=session.digital_rate):
            if start - WINDOW_S < 0 or start + WINDOW_S > duration:
                continue
            before = int(((starts >= start - WINDOW_S) & (starts < start)).sum()) / WINDOW_S
            after = int(((starts >= start) & (starts < start + WINDOW_S)).sum()) / WINDOW_S
            trains.append(
                {
                    "subject": recording.subject,
                    "group": GROUPS[recording.cohort],
                    "session": recording.name,
                    "train_start_s": start,
                    "train_duration_s": stop - start,
                    "rate_before_hz": before,
                    "rate_after_hz": after,
                }
            )
    foodsniff.capsule.write_table(trains, path=arguments.out / "trains.tsv")

    mice = []
    for subject in sorted({train["subject"] for train in trains}):
        chosen = [train for train in trains if train["subject"] == subject]
        change = numpy.array([train["rate_after_hz"] - train["rate_before_hz"] for train in chosen])
        test = scipy.stats.wilcoxon(change) if numpy.any(change != 0) else None
        mice.append(
            {
                "subject": subject,
                "group": chosen[0]["group"],
                "trains": len(chosen),
                "rate_before_hz": float(numpy.mean([train["rate_before_hz"] for train in chosen])),
                "rate_after_hz": float(numpy.mean([train["rate_after_hz"] for train in chosen])),
                "mean_change_hz": float(change.mean()),
                "p": float(test.pvalue) if test else 1.0,
            }
        )
    foodsniff.capsule.write_table(mice, path=arguments.out / "mice.tsv")

    def responds(mouse: dict, /) -> bool:
        return mouse["mean_change_hz"] > 0 and mouse["p"] < 0.05

    claims = {}
    for group, expected in (("ChR2", True), ("GFP", False)):
        chosen = [mouse for mouse in mice if mouse["group"] == group]
        supported = all(responds(mouse) == expected for mouse in chosen)
        statement = (
            "In ChR2-injected mice (n = 3), photostimulation of the olfactory bulb evokes a transient increase in breathing rate."
            if expected
            else "In GFP-injected control mice (n = 3), trains of light pulses do not evoke any response."
        )
        claims[f"breathing-response-{group.lower()}"] = foodsniff.claims.test_claim(
            statement=statement,
            location=LOCATION,
            text=", ".join(
                f"{mouse['subject']} {mouse['mean_change_hz']:+.1f} Hz (P = {mouse['p']:.3f})" for mouse in chosen
            ),
            test={
                "name": f"Wilcoxon signed-rank test, per mouse, of the breathing rate in the {WINDOW_S:g} s after train onset against the {WINDOW_S:g} s before",
                "criterion": ("every mouse" if expected else "no mouse")
                + " breathes faster after train onset with p below 0.05",
                "mice": {
                    mouse["subject"]: {
                        key: round(value, 3) if isinstance(value, float) else value
                        for key, value in mouse.items()
                        if key not in ("subject", "group")
                    }
                    for mouse in chosen
                },
            },
            supported=supported,
            reported={"text": "transient increase in breathing rate" if expected else "no response", "n": "3 mice"},
            criterion="Qualitatively reproduced if the test supports the statement, since the paper gives no number to match.",
            outcome=foodsniff.claims.grade(reproduced=False, qualitatively=supported),
            evidence=(
                f"{sum(mouse['trains'] for mouse in chosen)} trains in {len(chosen)} mice. These files hold no pose estimation "
                "or video, so trains cannot be split into those during and between feeding bouts, as the paper does."
            ),
        )
    foodsniff.claims.write_claims(
        out=arguments.out, capsule=CAPSULE, claims=claims, assets=foodsniff.dandiset.read_manifest(arguments.manifest)
    )


if __name__ == "__main__":
    main()
