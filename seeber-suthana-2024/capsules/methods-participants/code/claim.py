"""
Methods, "Participants" and "iEEG recording": who took part and how many channels were analysed.

The paper: "Five participants (24-40 years old; three males and two females)", "up to four bipolar channels in
each participant", and a model of "all 18 channels within the MTL".
"""

import collections

import navigation.nwb
import stamped.claims
import stamped.dandiset
import stamped.tables

CAPSULE = "methods-participants"
LOCATION = 'Methods, "Participants", "iEEG recording" and "Reconstructing imagined positions"'
COUNT = "Reproduced if the count in the file is the count the paper gives."


def main() -> None:
    arguments = stamped.tables.arguments()
    figures = navigation.nwb.load(arguments.manifest)

    subjects = figures.subjects
    channels = collections.Counter(electrode["subject"] for electrode in figures.electrodes)
    rows = [{**subject, "channels": channels[subject["subject"]]} for subject in subjects]
    stamped.tables.write_table(rows, path=arguments.out / "participants.tsv")
    stamped.tables.write_table(figures.electrodes, path=arguments.out / "channels.tsv")

    ages = [int(subject["age"].removeprefix("P").removesuffix("Y")) for subject in subjects]
    sexes = collections.Counter(subject["sex"] for subject in subjects)
    evidence = "Read from general/SubjectsTable and general/extracellular_ephys/electrodes of the NWB file."
    in_range = [24 <= age <= 40 for age in ages]
    claims = {
        "participants": stamped.claims.number_claim(
            statement="Five participants volunteered for this study.",
            location=LOCATION,
            value=len(subjects),
            text=str(len(subjects)),
            unit=None,
            reported={"value": 5, "unit": "participants"},
            criterion=COUNT,
            outcome=stamped.claims.grade(reproduced=len(subjects) == 5, qualitatively=False),
            evidence=evidence,
        ),
        "age-range": stamped.claims.number_claim(
            statement="The participants were 24 to 40 years old.",
            location=LOCATION,
            value=max(ages),
            text=f"{min(ages)} to {max(ages)} years",
            unit="years",
            reported={"text": "24 to 40 years"},
            criterion=(
                "Reproduced if the youngest and the oldest participant in the file are 24 and 40 years old. "
                "Qualitatively reproduced if every age in the file lies within 24 to 40 years."
            ),
            outcome=stamped.claims.grade(reproduced=(min(ages), max(ages)) == (24, 40), qualitatively=all(in_range)),
            evidence=evidence + f" The file gives the ages {', '.join(str(age) for age in ages)} years, "
            f"{in_range.count(False)} of them outside the range the paper gives.",
            detail={"ages_years": ages},
        ),
        "sex": stamped.claims.number_claim(
            statement="Three participants were male and two female.",
            location=LOCATION,
            value=sexes["M"],
            text=f"{sexes['M']} male, {sexes['F']} female",
            unit=None,
            reported={"text": "3 male, 2 female"},
            criterion=COUNT,
            outcome=stamped.claims.grade(reproduced=(sexes["M"], sexes["F"]) == (3, 2), qualitatively=False),
            evidence=evidence,
        ),
        "channels": stamped.claims.number_claim(
            statement="The analyses used 18 channels within the medial temporal lobe, up to four in each participant.",
            location=LOCATION,
            value=len(figures.electrodes),
            text=f"{len(figures.electrodes)} channels, {min(channels.values())} to {max(channels.values())} a participant",
            unit=None,
            reported={"value": 18, "unit": "channels"},
            criterion=COUNT + " No participant may have more than four.",
            outcome=stamped.claims.grade(
                reproduced=len(figures.electrodes) == 18 and max(channels.values()) <= 4, qualitatively=False
            ),
            evidence=evidence,
            detail={"channels_by_participant": dict(channels)},
        ),
    }
    stamped.claims.write_claims(
        out=arguments.out, capsule=CAPSULE, claims=claims, assets=stamped.dandiset.read_manifest(arguments.manifest)
    )


if __name__ == "__main__":
    main()
