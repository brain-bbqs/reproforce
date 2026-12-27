"""
Fig. 3d: temporal consistency of theta dynamics during sole treadmill walking.

The paper: "The highest level of temporal consistency was observed during real-world navigation [...], whereas
this consistency was absent during sole treadmill walking (P = 0.964)."
"""

import navigation.analyses
import navigation.criteria as criteria
import navigation.nwb
import navigation.statistics as statistics
import stamped.claims
import stamped.dandiset
import stamped.tables

CAPSULE = "fig3d-consistency-control"
LOCATION = 'Results, "Shared neural dynamics in real and imagined navigation"; Fig. 3d'


def main() -> None:
    arguments = stamped.tables.arguments()
    figures = navigation.nwb.load(arguments.manifest)

    stamped.tables.write_table(
        navigation.analyses.consistency_table(figures), path=arguments.out / "temporal_consistency.tsv"
    )
    control = figures.consistency["control"]
    probability = statistics.sign_flip(control, random=statistics.generator())
    claims = {
        "control-consistency": stamped.claims.test_claim(
            statement="Temporal consistency was absent during sole treadmill walking.",
            location=LOCATION,
            text=f"mean {control.mean():.3f}, P = {probability:.3f}",
            test={
                "name": "one-sided sign-flip permutation test that the mean temporal consistency over channels exceeds zero",
                "mean": round(float(control.mean()), 4),
                "p": probability,
                "permutations": statistics.PERMUTATIONS,
                "channels": len(control),
            },
            supported=probability >= 0.05,
            reported={"p": 0.964},
            criterion=criteria.PROBABILITY,
            outcome=criteria.probability(probability, reported=0.964),
            evidence=(
                "The file holds the temporal consistency of each of the 18 channels in the control condition. The "
                "paper does not say how it tested a single condition; the sign of each channel's value is flipped "
                "at random here, which keeps every value within its participant."
            ),
        )
    }
    stamped.claims.write_claims(
        out=arguments.out, capsule=CAPSULE, claims=claims, assets=stamped.dandiset.read_manifest(arguments.manifest)
    )


if __name__ == "__main__":
    main()
