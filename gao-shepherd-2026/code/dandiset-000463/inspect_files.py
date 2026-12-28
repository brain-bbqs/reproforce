"""
Run NWB Inspector on NWB files of EMBER Dandiset 000463, each laid out beside its video as in the archive.

An ``ImageSeries`` names its video by a path relative to the NWB file, so NWB Inspector can only find the video when
both lie as they do in the Dandiset. For each path named, this script downloads the NWB file and the video it names
into ``--work``, at their paths in the Dandiset, and prints how many messages each check of the inspector gives. Run
from the repository root:

    PYTHONPATH=gao-shepherd-2026/code python gao-shepherd-2026/code/dandiset-000463/inspect_files.py \\
        --work /scratch/layout sub-X/sub-X_ses-Y_image.nwb
"""

import argparse
import collections
import pathlib
import shutil
import warnings

import h5py
import nwbinspector

import foodsniff.dandiset
import foodsniff.nwb

DANDISET = "000463"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("paths", nargs="+", help="Paths of NWB files in the Dandiset")
    parser.add_argument("--work", type=pathlib.Path, required=True, help="A directory to lay the files out in")
    arguments = parser.parse_args()
    listed = {row["path"]: row for row in foodsniff.dandiset.list_assets(dandiset=DANDISET, glob="*")}
    for path in arguments.paths:
        local = arguments.work / path
        local.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(foodsniff.dandiset.fetch_asset(listed[path]), local)
        with h5py.File(local, "r") as file:
            videos = [
                foodsniff.nwb.text(name)
                for series in file["acquisition"].values()
                if "external_file" in series
                for name in series["external_file"][()]
            ]
        for video in videos:
            target = local.parent / video
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(foodsniff.dandiset.fetch_asset(listed[str(pathlib.PurePosixPath(path).parent / video)]), target)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            messages = list(nwbinspector.inspect_nwbfile(nwbfile_path=str(local)))
        counts = collections.Counter((message.importance.name, message.check_function_name) for message in messages)
        print(f"{path}: {len(messages)} messages, {len(videos)} video beside it")
        for (importance, check), count in sorted(counts.items()):
            print(f"    {importance} {check}: {count}")


if __name__ == "__main__":
    main()
