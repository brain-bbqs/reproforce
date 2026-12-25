"""
Fig. 2G and 2H: the slope of cophase against phase for each breathing cycle around the food sniff.

The paper: "The slope changed from an initial value close to -1 (-0.98 +/- 0.14, median +/- m.a.d., at the
inspiration before the preceding inspiration) to a value of ~0 when the food sniff occurred (-0.07 +/- 0.04,
Wilcoxon signed-rank test, W = 0, P = 0.031) and remained low thereafter (-0.06 +/- 0.13, first inspiration after
the food sniff; -0.03 +/- 0.16, second inspiration after the food sniff)."
"""

import numpy

import foodsniff.analyses
import foodsniff.capsule
import foodsniff.claims
import foodsniff.dandiset
import foodsniff.resetting

CAPSULE = "fig2h-reset-slope"
LOCATION = 'Results, "The breathing rhythm adjusts abruptly around food sniffs"; Fig. 2G and 2H'
REPORTED = {-2: (-0.98, 0.14), 0: (-0.07, 0.04), 1: (-0.06, 0.13), 2: (-0.03, 0.16)}
NAMES = {-2: "before-preceding", 0: "food-sniff", 1: "first-after", 2: "second-after"}
TOLERANCE = 0.15


def main() -> None:
    arguments = foodsniff.capsule.arguments()
    recordings = foodsniff.capsule.load(arguments.manifest)
    events, fits = foodsniff.resetting.regressions(recordings)
    foodsniff.capsule.write_table(events, path=arguments.out / "phase_cophase.tsv")
    foodsniff.capsule.write_table(fits, path=arguments.out / "regressions.tsv")
    slopes = foodsniff.resetting.across_mice(fits, measure="slope")
    test = foodsniff.analyses.signed_rank(numpy.array(slopes[-2]["values"]), numpy.array(slopes[0]["values"]))
    reset = slopes[-2]["median"] < -0.5 and all(abs(slopes[cycle]["median"]) < 0.3 for cycle in (0, 1, 2))

    evidence = (
        f"Linear regression of cophase on phase per mouse ({len(slopes[0]['values'])} mice, "
        f"{sum(fit['events'] for fit in fits if fit['cycle'] == 0)} food sniffs), phase and cophase as in "
        "foodsniff.analyses.reset_coordinates. regressions.tsv holds every mouse and cycle."
    )
    criterion = (
        f"Reproduced if the median across mice is within {TOLERANCE} of the reported one. Qualitatively reproduced "
        "if the slope is below -0.5 two cycles before the food sniff and within 0.3 of zero from the food-sniff cycle on."
    )
    claims = {}
    for cycle, (reported, spread) in REPORTED.items():
        found = slopes[cycle]
        claims[f"slope-{NAMES[cycle]}"] = foodsniff.claims.number_claim(
            statement=f"The slope of cophase on phase is {reported} +/- {spread} (median +/- m.a.d.) at cycle {cycle}.",
            location=LOCATION,
            value=round(found["median"], 3),
            text=f"{found['median']:.2f} ± {found['mad']:.2f}",
            unit=None,
            reported={"value": reported, "mad": spread, "n": "6 mice"},
            criterion=criterion,
            outcome=foodsniff.claims.grade(
                reproduced=foodsniff.claims.within(value=found["median"], reported=reported, tolerance=TOLERANCE),
                qualitatively=reset,
            ),
            evidence=evidence,
            detail={"mice": found["values"], "mad": round(found["mad"], 3)},
        )
    claims["slope-changes-at-food-sniff"] = foodsniff.claims.test_claim(
        statement="The slope changes from close to -1 to about 0 when the food sniff occurs (W = 0, P = 0.031).",
        location=LOCATION,
        text=f"W = {test['W']:g}, P = {test['p']:.3f}",
        test={
            **test,
            "criterion": "p below 0.05, between the slopes two cycles before the food sniff and at the food-sniff cycle",
        },
        supported=test["p"] < 0.05,
        reported={"W": 0, "p": 0.031, "n": "6 mice"},
        criterion="Reproduced if the test is significant at 0.05, as reported.",
        outcome=foodsniff.claims.grade(reproduced=test["p"] < 0.05, qualitatively=False),
        evidence=evidence,
    )
    foodsniff.claims.write_claims(
        out=arguments.out, capsule=CAPSULE, claims=claims, assets=foodsniff.dandiset.read_manifest(arguments.manifest)
    )


if __name__ == "__main__":
    main()
