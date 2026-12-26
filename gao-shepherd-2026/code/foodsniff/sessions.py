"""What each NWB file of EMBER Dandiset 000463 says about its session outside its arrays.

The Dandiset records the experimental condition of a session only in free text: the subject label, whose prefix
names the cohort, and the NWB ``identifier``, which the acquisition software built from the cohort, mouse, day and,
for some cohorts, the food or the treatment. ``describe`` turns both into columns. Nothing here is inferred from the
recorded signals.
"""

import re

COHORTS = {
    "msn": "thermistor",
    "emg": "thermistor+emg",
    "ADPTM": "food-novelty",
    "mpn": "food-novelty-naive",
    "CC": "unlabelled-2024-05",
    "m26": "unlabelled-2024-04",
    "RF": "methimazole",
    "obchr": "olfactory-bulb-ChR2",
    "obgfp": "olfactory-bulb-GFP",
    "vgc": "VGAT-control",
    "vgm": "VGAT-M1",
    "vg": "VGAT-M2",
}
DAY = re.compile(r"[dD]_?(\d{2})(?!\d)")


def cohort_of(subject: str, /) -> str:
    """The cohort a subject label belongs to, by its prefix or, for the methimazole mice, its suffix."""
    if subject.endswith("RF"):
        return COHORTS["RF"]
    for prefix in sorted(COHORTS, key=len, reverse=True):
        if subject.startswith(prefix):
            return COHORTS[prefix]
    return "unknown"


def describe(*, subject: str, identifier: str) -> dict:
    """The cohort, experimental day and food named by a session's subject label and identifier."""
    stem = re.sub(r"-\d{10,14}(_Full_60)?$", "", identifier)
    day = DAY.search(stem)
    lowered = stem.lower()
    if "sunflower" in lowered or lowered.endswith("_s_"):
        food = "seed"
    elif "pellet" in lowered:
        food = "pellet"
    else:
        food = "n/a"
    description = {
        "cohort": cohort_of(subject),
        "day": int(day.group(1)) if day else None,
        "food": food,
        "methimazole_label": "methimazole" in lowered,
    }
    return description
