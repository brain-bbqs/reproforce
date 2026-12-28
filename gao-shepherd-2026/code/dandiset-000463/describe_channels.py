"""
Make the descriptions of the acquisition series name the channels each holds, in NWB files of EMBER Dandiset 000463.

Every file describes ``AnalogInput`` as "Column 1: Thermistor, Column 2: None" and ``DigitalInput`` as three
columns, however many channels the file holds. ``repackage.py`` now writes a description of the channels held.
This script corrects the files that were written before it did: it downloads a file, overwrites the two
``description`` attributes where they name a channel the series lacks, and replaces the asset. A file whose
descriptions fit already is left alone, so the script can be run again. It needs the ``dandi`` package and an
owner's API key in ``EMBER_DANDI_API_KEY``. Run from the repository root, for every NWB file or for those named:

    python gao-shepherd-2026/code/dandiset-000463/describe_channels.py --work /scratch/nwb
    python gao-shepherd-2026/code/dandiset-000463/describe_channels.py --work /scratch/nwb sub-X/sub-X_ses-Y_image.nwb
"""

import argparse
import pathlib

import h5py
import in_place
import repackage


def describe(local: pathlib.Path, /, *, path: str = "") -> dict[str, str]:
    """Overwrite the descriptions that name absent channels, and return the new ones by series."""
    changed = {}
    with h5py.File(local, "r+") as file:
        for name in repackage.SERIES:
            series = file.get(f"acquisition/{name}")
            if series is None or "description" not in series.attrs:
                continue
            current = str(series.attrs["description"])
            wanted = repackage.corrected_description(current, shape=series["data"].shape)
            if wanted != current:
                series.attrs["description"] = wanted
                changed[name] = wanted
    return changed


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("paths", nargs="*", help="Paths of NWB files in the Dandiset; every NWB file when none")
    parser.add_argument("--work", type=pathlib.Path, required=True, help="A directory for the files in passing")
    arguments = parser.parse_args()
    in_place.edit_assets(arguments.paths, work=arguments.work, edit=describe, label="descriptions")


if __name__ == "__main__":
    main()
