"""
Whether the NWB file of the Dandiset holds the values of the authors' deposit.

The paper's source data are the four MATLAB files of Zenodo 10.5281/zenodo.13743052, which the authors' own
scripts plot. The Dandiset's file was converted from them. Every other capsule reads the Dandiset, so its results
stand for the paper only as far as the conversion kept the values. This capsule compares every array.
"""

import navigation.agreement
import navigation.deposit
import navigation.nwb
import stamped.claims
import stamped.dandiset
import stamped.tables

CAPSULE = "deposit-agreement"
LOCATION = "Data availability; Source Data Figs. 3 and 4; Zenodo 10.5281/zenodo.13743052"


def main() -> None:
    arguments = stamped.tables.arguments()
    figures = navigation.nwb.load(arguments.manifest)
    deposit = navigation.deposit.arrays(navigation.deposit.fetch())

    rows = navigation.agreement.compare(figures, deposit)
    stamped.tables.write_table(rows, path=arguments.out / "agreement.tsv")

    held = [row for row in rows if row["in_nwb"] != "no"]
    identical = [row for row in held if row["identical"] == "yes"]
    absent = [row for row in rows if row["in_nwb"] == "no"]
    differing = [row for row in held if row["identical"] != "yes"]
    values = sum(row["values"] for row in identical)
    names = ", ".join(sorted({row["variable"] for row in absent}))
    claims = {
        "values-kept": stamped.claims.test_claim(
            statement="Every array of the deposit that the NWB file holds has the deposit's values.",
            location=LOCATION,
            text=f"{len(identical)} of {len(held)} arrays identical, {values:,} values",
            test={
                "name": "largest absolute difference between each array of the deposit and its copy in the NWB file",
                "arrays_compared": len(held),
                "arrays_identical": len(identical),
                "values_identical": values,
                "arrays_differing": [f"{row['file']}:{row['variable']}" for row in differing],
            },
            supported=len(identical) == len(held),
            reported={"text": "the Dandiset is a conversion of the deposit"},
            criterion="Reproduced if every array compared is identical, bit for bit. Qualitatively reproduced if every difference is below 1e-9. Not reproduced otherwise.",
            outcome=stamped.claims.grade(
                reproduced=len(identical) == len(held),
                qualitatively=all(row["same_shape"] == "yes" and row["max_abs_difference"] < 1e-9 for row in held),
            ),
            evidence=(
                "navigation.agreement.MAPPING names where each variable of the deposit lies in the file. The "
                "group mean walks (left_track, right_track) are not stored: they are derived from the walks of "
                "the five participants as the deposit's plot_Figure2.m derives them, and compared too. Complex "
                "errors are stored as two real columns."
            ),
        ),
        "arrays-present": stamped.claims.number_claim(
            statement="The NWB file holds every array of the deposit.",
            location=LOCATION,
            value=len(held),
            text=f"{len(held)} of {len(rows)}; absent: {names}",
            unit="arrays",
            reported={"value": len(rows), "unit": "arrays"},
            criterion="Reproduced if the file holds every variable of the deposit's four MAT files. Qualitatively reproduced if it holds every variable that a number or test of the paper rests on. Not reproduced otherwise.",
            outcome=stamped.claims.grade(reproduced=not absent, qualitatively=True),
            evidence=(
                "The absent variables are the turn samples of the example participant (the vertical lines of "
                "Fig. 2b), the samples that bound the segments of each route, and the control condition's "
                "reconstruction along the routes, which the deposit's scripts load and do not plot. No number of "
                "the paper rests on them. A capsule that needs turn times derives them from the walks."
            ),
            detail={"absent": [f"{row['file']}:{row['variable']}" for row in absent]},
        ),
    }
    stamped.claims.write_claims(
        out=arguments.out, capsule=CAPSULE, claims=claims, assets=stamped.dandiset.read_manifest(arguments.manifest)
    )


if __name__ == "__main__":
    main()
