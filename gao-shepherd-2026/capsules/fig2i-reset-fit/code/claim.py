"""
Fig. 2I: the coefficient of determination of cophase against phase for each breathing cycle around the food sniff.

The paper: "The coefficient of determination changed from initially high values (0.54 +/- 0.20, median +/- m.a.d.,
at the inspiration before the preceding inspiration) to low values (0.17 +/- 0.13, W = 0, P = 0.031) and remained
low thereafter (0.02 +/- 0.01, W = 0, P = 0.031, first inspiration after the food sniff; 0.03 +/- 0.02, W = 0,
P = 0.031, second inspiration after the food sniff)."
"""

import numpy

import foodsniff.analyses
import foodsniff.capsule
import foodsniff.claims
import foodsniff.dandiset
import foodsniff.resetting

CAPSULE = "fig2i-reset-fit"
LOCATION = 'Results, "The breathing rhythm adjusts abruptly around food sniffs"; Fig. 2I'
REPORTED = {-2: (0.54, 0.20), 0: (0.17, 0.13), 1: (0.02, 0.01), 2: (0.03, 0.02)}
NAMES = {-2: "before-preceding", 0: "food-sniff", 1: "first-after", 2: "second-after"}
TOLERANCE = 0.15


def main() -> None:
    arguments = foodsniff.capsule.arguments()
    recordings = foodsniff.capsule.load(arguments.manifest)
    events, fits = foodsniff.resetting.regressions(recordings)
    foodsniff.capsule.write_table(fits, path=arguments.out / "regressions.tsv")
    fit = foodsniff.resetting.across_mice(fits, measure="r_squared")
    tests = {
        cycle: foodsniff.analyses.signed_rank(numpy.array(fit[-2]["values"]), numpy.array(fit[cycle]["values"]))
        for cycle in (0, 1, 2)
    }
    drops = fit[-2]["median"] > 2 * max(fit[cycle]["median"] for cycle in (0, 1, 2))

    evidence = (
        f"Linear regression of cophase on phase per mouse ({len(fit[0]['values'])} mice), as in the capsule "
        "fig2h-reset-slope. regressions.tsv holds every mouse and cycle."
    )
    criterion = (
        f"Reproduced if the median across mice is within {TOLERANCE} of the reported one. Qualitatively reproduced "
        "if the median two cycles before the food sniff is more than twice that of each later cycle."
    )
    claims = {}
    for cycle, (reported, spread) in REPORTED.items():
        found = fit[cycle]
        claims[f"r-squared-{NAMES[cycle]}"] = foodsniff.claims.number_claim(
            statement=f"The coefficient of determination is {reported} +/- {spread} (median +/- m.a.d.) at cycle {cycle}.",
            location=LOCATION,
            value=round(found["median"], 3),
            text=f"{found['median']:.2f} ± {found['mad']:.2f}",
            unit=None,
            reported={"value": reported, "mad": spread, "n": "6 mice"},
            criterion=criterion,
            outcome=foodsniff.claims.grade(
                reproduced=foodsniff.claims.within(value=found["median"], reported=reported, tolerance=TOLERANCE),
                qualitatively=drops,
            ),
            evidence=evidence,
            detail={"mice": found["values"], "mad": round(found["mad"], 3)},
        )
    for cycle, test in tests.items():
        claims[f"r-squared-drops-{NAMES[cycle]}"] = foodsniff.claims.test_claim(
            statement=f"The coefficient of determination at cycle {cycle} is lower than two cycles before the food sniff (W = 0, P = 0.031).",
            location=LOCATION,
            text=f"W = {test['W']:g}, P = {test['p']:.3f}",
            test={**test, "criterion": "p below 0.05"},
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
