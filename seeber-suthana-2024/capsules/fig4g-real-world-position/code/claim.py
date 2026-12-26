"""
Fig. 4g,h: reconstruction of relative position in real-world navigation.

The paper: "Our results indicated that relative segment positions could be reconstructed better than chance
during real-world navigation (delta = 0.63, 95% CI 0.61 to 0.64, P < 0.001)."
"""

import numpy

import navigation.criteria as criteria
import navigation.nwb
import navigation.statistics as statistics
import stamped.claims
import stamped.dandiset
import stamped.tables

CAPSULE = "fig4g-real-world-position"
LOCATION = 'Results, "Reconstructing imagined positions"; Fig. 4g,h'


def main() -> None:
    arguments = stamped.tables.arguments()
    figures = navigation.nwb.load(arguments.manifest)
    errors = figures.errors

    delta = statistics.median_absolute_error(errors["real"])
    low, high = statistics.bootstrap_interval(
        statistics.median_absolute_error, errors["real"], random=statistics.generator()
    )
    probability = statistics.label_permutation(errors["real"], errors["control"], random=statistics.generator(1))
    stamped.tables.write_table(
        [
            {
                "condition": condition,
                "samples": len(values),
                "median_absolute_error_rad": statistics.median_absolute_error(values),
                "mean_direction_rad": statistics.circular_mean(values)[0],
                "resultant_length": statistics.circular_mean(values)[1],
            }
            for condition, values in errors.items()
        ],
        path=arguments.out / "reconstruction_errors.tsv",
    )

    # The file also holds a reconstruction and the route structure along both routes. The error between those two
    # is not the error the file holds, and is reported beside it.
    estimate = numpy.concatenate([figures.reconstruction[("real", d)] for d in navigation.nwb.DIRECTIONS])
    model = numpy.concatenate([figures.route_model[d] for d in navigation.nwb.DIRECTIONS])
    rebuilt = numpy.angle((estimate[:, 0] + 1j * estimate[:, 1]) * numpy.conj(model[:, 0] + 1j * model[:, 1]))
    difference = numpy.angle(numpy.exp(1j * (rebuilt - errors["real"])))

    floor = 1 / (1 + statistics.PERMUTATIONS)
    evidence = (
        f"The file holds {len(errors['real'])} reconstruction errors of real-world navigation as complex numbers "
        "of length one. The paper does not define delta; the median size of the error angle, in radians, gives "
        "the printed value, and half of pi is the value of errors at random. The errors are taken as given: the "
        "file holds no theta series of single channels, so the reconstruction model cannot be fitted again. The "
        "angle between the reconstruction and the route structure that the file also holds differs from the stored "
        f"error by a median of {numpy.median(numpy.abs(difference)):.2f} rad, and has a median size of "
        f"{statistics.median_absolute_error(rebuilt):.2f} rad, so the stored errors were not computed from them."
    )
    statement = "Relative segment positions could be reconstructed better than chance during real-world navigation."
    claims = {
        "median-error": stamped.claims.number_claim(
            statement=statement,
            location=LOCATION,
            value=round(delta, 4),
            text=f"{delta:.2f} rad",
            unit="rad",
            reported={"value": 0.63, "unit": "rad"},
            criterion=criteria.NUMBER,
            outcome=criteria.number(delta, reported="0.63"),
            evidence=evidence,
            detail={"chance_rad": float(numpy.pi / 2)},
        ),
        "interval": stamped.claims.number_claim(
            statement=statement + " (95% confidence interval)",
            location=LOCATION,
            value=round(low, 4),
            text=f"{low:.2f} to {high:.2f} rad",
            unit="rad",
            reported={"text": "0.61 to 0.64"},
            criterion=criteria.INTERVAL,
            outcome=criteria.interval((low, high), reported=("0.61", "0.64")),
            evidence=evidence
            + f" The paper does not name the method of its interval. Errors are resampled with replacement here, "
            f"{statistics.BOOTSTRAPS} times, which treats neighbouring samples as independent.",
        ),
        "permutation-test": stamped.claims.test_claim(
            statement=statement + " (permutation test against the control condition)",
            location=LOCATION,
            text=stamped.claims.probability_text(probability, floor=floor),
            test={
                "name": "one-sided permutation test: labels of the errors of real-world navigation and of the control condition reassigned at random",
                "p": probability,
                "permutations": statistics.PERMUTATIONS,
                "control_median_error_rad": round(statistics.median_absolute_error(errors["control"]), 4),
            },
            supported=probability < 0.05,
            reported={"p": "< 0.001"},
            criterion=criteria.PROBABILITY,
            outcome=criteria.probability(probability, below=0.001),
            evidence=evidence
            + " The Methods describe this reassignment of labels, and a second null of positions shifted at random, "
            "which needs the estimated positions and is not run.",
        ),
    }
    stamped.claims.write_claims(
        out=arguments.out, capsule=CAPSULE, claims=claims, assets=stamped.dandiset.read_manifest(arguments.manifest)
    )


if __name__ == "__main__":
    main()
