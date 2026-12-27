"""
Fig. 3b: theta of single trials, and the temporal consistency computed from them.

The paper: "We analysed the timing of these bouts of increased amplitudes at theta frequencies on a single-trial
level and observed their alignment with upcoming turns (Fig. 3b). [...] This finding suggests that theta bouts
exhibited task-related alignment across trials."
"""

import numpy

import navigation.nwb
import navigation.statistics as statistics
import stamped.claims
import stamped.dandiset
import stamped.tables

CAPSULE = "fig3b-single-trial-alignment"
LOCATION = 'Results, "Theta dynamics during real-world navigation"; Fig. 3b'
SHUFFLES = 1000


def main() -> None:
    arguments = stamped.tables.arguments()
    figures = navigation.nwb.load(arguments.manifest)
    trials = figures.example_trials

    consistency = statistics.split_half_consistency(trials, random=statistics.generator())
    # The null: every trial shifted in time by its own random amount, which keeps each trial's bouts and breaks
    # their alignment across trials.
    random = statistics.generator(1)
    null = numpy.empty(SHUFFLES)
    for index in range(SHUFFLES):
        shifts = random.integers(0, len(trials), size=trials.shape[1])
        shifted = numpy.column_stack([numpy.roll(trials[:, trial], shift) for trial, shift in enumerate(shifts)])
        null[index] = statistics.split_half_consistency(shifted, splits=20, random=random)
    probability = float((1 + numpy.sum(null >= consistency)) / (1 + SHUFFLES))
    stamped.tables.write_table(
        [{"shuffle": index, "consistency": float(value)} for index, value in enumerate(null)],
        path=arguments.out / "shifted_trials_consistency.tsv",
    )

    deposited = [
        float(figures.consistency["real"][index])
        for index, electrode in enumerate(figures.electrodes)
        if electrode["subject"] == "S4"
    ]
    supported = probability < 0.05
    claims = {
        "single-trial-alignment": stamped.claims.test_claim(
            statement="Theta bouts exhibited task-related alignment across trials.",
            location=LOCATION,
            text=f"temporal consistency {consistency:.2f} over {trials.shape[1]} trials, {stamped.claims.probability_text(probability, floor=1 / (1 + SHUFFLES))}",
            test={
                "name": "split-half temporal consistency (1,000 random splits) against trials each shifted in time at random",
                "consistency": round(consistency, 3),
                "null_mean": round(float(null.mean()), 3),
                "null_97_5_percentile": round(float(numpy.percentile(null, 97.5)), 3),
                "p": probability,
                "trials": trials.shape[1],
                "shuffles": SHUFFLES,
            },
            supported=supported,
            reported={"text": "theta bouts align across trials"},
            criterion=(
                "The paper gives no number for the example. Qualitatively reproduced if the temporal consistency "
                "of the example trials exceeds that of 95% of sets of trials shifted in time at random."
            ),
            outcome=stamped.claims.grade(reproduced=False, qualitatively=supported),
            evidence=(
                "The file holds the theta of 35 time-warped trials of one channel of participant 4, and does not "
                "say which channel or route. The temporal consistency the file holds for that participant's four "
                f"channels in real-world navigation is {', '.join(f'{value:.2f}' for value in deposited)}, over "
                "the trials of both routes, so none need equal the value computed here."
            ),
        )
    }
    stamped.claims.write_claims(
        out=arguments.out, capsule=CAPSULE, claims=claims, assets=stamped.dandiset.read_manifest(arguments.manifest)
    )


if __name__ == "__main__":
    main()
