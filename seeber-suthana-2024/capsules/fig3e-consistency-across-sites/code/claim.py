"""
Fig. 3e: temporal consistency in real-world navigation against imagined navigation, channel by channel.

The paper: "Our analysis revealed a spatial correlation in the temporal consistency values (linear mixed-effect
model, r = 0.67, beta = 0.75, df = 16, 95% CI 0.25 to 1.24, P = 0.006) between these conditions. Notably, recording
channels demonstrating heightened temporal consistency during real-world navigation, such as within the left
anterior hippocampus, were found to manifest a similar pattern during imagined navigation."
"""

import matplotlib.pyplot
import numpy
import scipy.stats

import navigation.analyses
import navigation.criteria as criteria
import navigation.nwb
import navigation.statistics as statistics
import stamped.claims
import stamped.dandiset
import stamped.tables

CAPSULE = "fig3e-consistency-across-sites"
LOCATION = 'Results, "Shared neural dynamics in real and imagined navigation"; Fig. 3e'


def in_left_hippocampus(location: str, /) -> bool:
    """Whether a bipolar channel is on the left with at least one contact in the hippocampus (HP)."""
    side, _, contacts = location.partition(" ")
    inside = side == "Left" and "HP" in contacts.split("/")
    return inside


def main() -> None:
    arguments = stamped.tables.arguments()
    figures = navigation.nwb.load(arguments.manifest)

    rows = navigation.analyses.consistency_table(figures)
    stamped.tables.write_table(rows, path=arguments.out / "temporal_consistency.tsv")
    real, imagined = figures.consistency["real"], figures.consistency["imagined"]
    model = statistics.mixed_model(real, imagined, groups=figures.channel_subjects)
    pearson = statistics.correlation(real, imagined)
    spearman = float(scipy.stats.spearmanr(real, imagined)[0])

    left = numpy.array([in_left_hippocampus(row["location"]) for row in rows])
    combined = real + imagined
    top = numpy.argsort(combined)[::-1][:5]
    rank_test = scipy.stats.mannwhitneyu(combined[left], combined[~left], alternative="greater")

    figure, axis = matplotlib.pyplot.subplots(figsize=(4.5, 4))
    axis.plot(imagined[~left], real[~left], "o", color="tab:blue", fillstyle="none", label="other MTL")
    axis.plot(imagined[left], real[left], "o", color="tab:red", fillstyle="none", label="left hippocampus")
    axis.set(xlabel="imagined walks [corr]", ylabel="real-world walks [corr]")
    axis.legend()
    figure.savefig(arguments.out / "consistency_real_against_imagined.png", dpi=100, bbox_inches="tight")

    evidence = (
        "The file holds the temporal consistency of each of the 18 channels in each condition and the participant "
        "of each channel. The model is real-world consistency on imagined consistency with a random intercept for "
        "each participant, fitted by maximum likelihood, with residual degrees of freedom."
    )
    statement = "Temporal consistency values were spatially correlated between real-world and imagined navigation."
    claims = {
        "slope": stamped.claims.number_claim(
            statement=statement + " (slope of the linear mixed-effects model)",
            location=LOCATION,
            value=round(model["beta"], 4),
            text=f"{model['beta']:.2f}",
            unit=None,
            reported={"value": 0.75, "df": 16},
            criterion=criteria.NUMBER,
            outcome=criteria.number(model["beta"], reported="0.75"),
            evidence=evidence,
            detail=model,
        ),
        "slope-interval": stamped.claims.number_claim(
            statement=statement + " (95% confidence interval of the slope)",
            location=LOCATION,
            value=round(model["ci_low"], 4),
            text=f"{model['ci_low']:.2f} to {model['ci_high']:.2f}",
            unit=None,
            reported={"text": "0.25 to 1.24"},
            criterion=criteria.INTERVAL,
            outcome=criteria.interval((model["ci_low"], model["ci_high"]), reported=("0.25", "1.24")),
            evidence=evidence,
        ),
        "slope-test": stamped.claims.test_claim(
            statement=statement + " (two-sided test of the slope)",
            location=LOCATION,
            text=f"P = {model['p']:.3f}",
            test={"name": "t test of the slope with 16 degrees of freedom", "p": model["p"], "df": model["df"]},
            supported=model["p"] < 0.05,
            reported={"p": 0.006},
            criterion=criteria.PROBABILITY,
            outcome=criteria.probability(model["p"], reported=0.006),
            evidence=evidence,
        ),
        "correlation": stamped.claims.number_claim(
            statement=statement + " (correlation coefficient)",
            location=LOCATION,
            value=round(pearson, 4),
            text=f"{pearson:.2f} (Pearson), {spearman:.2f} (Spearman)",
            unit=None,
            reported={"value": 0.67},
            criterion=criteria.NUMBER
            + " The value compared is Pearson's coefficient, which the Methods name for the consistency analyses.",
            outcome=criteria.number(pearson, reported="0.67"),
            evidence=evidence
            + f" Pearson's coefficient over the 18 channels is {pearson:.3f}. Spearman's rank coefficient is "
            f"{spearman:.3f}, which rounds to the printed 0.67; the paper does not say which it reports.",
            detail={"pearson": pearson, "spearman": spearman},
        ),
        "left-hippocampus": stamped.claims.test_claim(
            statement="The highest consistency electrodes were located in the left anterior hippocampus, in contrast to other regions within the MTL.",
            location=LOCATION,
            text=(
                f"{int(left[top].sum())} of the 5 most consistent channels have a contact in the left hippocampus, "
                f"as do {int(left.sum())} of all 18; P = {rank_test.pvalue:.3f}"
            ),
            test={
                "name": "one-sided Mann-Whitney U test that channels with a contact in the left hippocampus have the higher summed consistency of real-world and imagined navigation",
                "U": float(rank_test.statistic),
                "p": float(rank_test.pvalue),
                "left_hippocampal_channels": int(left.sum()),
                "left_hippocampal_among_top_five": int(left[top].sum()),
                "top_five": [rows[index]["label"] + " (" + rows[index]["location"] + ")" for index in top],
            },
            supported=bool(rank_test.pvalue < 0.05),
            reported={"text": "highest in the left anterior hippocampus (red circles of Fig. 3e)"},
            criterion=(
                "The paper gives no test. Qualitatively reproduced if channels with a contact in the left "
                "hippocampus have a higher summed consistency than the other channels, one-sided Mann-Whitney U "
                "test at 0.05. Not reproduced otherwise."
            ),
            outcome=stamped.claims.grade(reproduced=False, qualitatively=bool(rank_test.pvalue < 0.05)),
            evidence=(
                "The file gives each bipolar channel a side and the regions of its two contacts, such as 'Left "
                "HP/PRC'. It does not say which channels are anterior, nor which the paper drew in red, so every "
                "left channel with a contact labelled HP is counted."
            ),
        ),
    }
    stamped.claims.write_claims(
        out=arguments.out, capsule=CAPSULE, claims=claims, assets=stamped.dandiset.read_manifest(arguments.manifest)
    )


if __name__ == "__main__":
    main()
