"""
Validate the NWB files of EMBER Dandiset 000463 and check that each names a video the archive holds.

For every NWB file that ``../../dandiset-000463/assets.tsv`` pins, or for the paths named as the archive holds them
now, this script runs ``pynwb.validate``, reads the file with PyNWB, and checks that the one video its ``ImageSeries``
names is an asset of the Dandiset at that path. It also reports any video no file names, any asset that is neither
an NWB file nor a video, and any acquisition series still stored with channels first. Run from the repository root:

    PYTHONPATH=gao-shepherd-2026/code python gao-shepherd-2026/code/dandiset-000463/validate_files.py
"""

import argparse
import collections
import concurrent.futures
import pathlib
import warnings

import archive

import foodsniff.dandiset

TABLES = pathlib.Path(__file__).resolve().parents[2] / "dandiset-000463"
DANDISET = "000463"
SERIES = ("AnalogInput", "DigitalInput")


def check(item: tuple[str, pathlib.Path], /) -> dict:
    """The validation errors of one file, the videos it names, and the shapes of its acquisition series."""
    import pynwb

    path, local = item
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        errors = pynwb.validate(path=str(local))
        errors = errors[0] if isinstance(errors, tuple) else errors
        with pynwb.NWBHDF5IO(str(local), "r") as io:
            file = io.read()
            videos = [series for series in file.acquisition.values() if series.neurodata_type == "ImageSeries"]
            named = [str(name) for series in videos for name in series.external_file[:]]
            shapes = {name: tuple(file.acquisition[name].data.shape) for name in SERIES if name in file.acquisition}
    result = {"path": path, "errors": [str(error) for error in errors], "videos": named, "shapes": shapes}
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument(
        "paths", nargs="*", help="Paths to check as the archive holds them now; every pinned file if none"
    )
    arguments = parser.parse_args()
    if arguments.paths:
        listed = foodsniff.dandiset.list_assets(dandiset=DANDISET, glob="*.nwb")
        files = {row["path"]: foodsniff.dandiset.fetch_asset(row) for row in listed if row["path"] in arguments.paths}
    else:
        files = foodsniff.dandiset.fetch(TABLES / "assets.tsv")
    assets = [asset["path"] for asset in archive.list_assets(DANDISET)]
    videos = {path for path in assets if path.endswith(".mp4")}
    with concurrent.futures.ProcessPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(check, sorted(files.items()), chunksize=8))

    invalid = [(result["path"], result["errors"][:2]) for result in results if result["errors"]]
    used = {str(pathlib.PurePosixPath(result["path"]).parent / name) for result in results for name in result["videos"]}
    channels_first = [
        result["path"]
        for result in results
        if any(len(shape) > 1 and shape[0] < shape[1] for shape in result["shapes"].values())
    ]
    print(f"{len(results)} files; with validation errors: {len(invalid)}")
    for path, errors in invalid[:10]:
        print("invalid", path, errors)
    print("videos named per file:", dict(collections.Counter(len(result["videos"]) for result in results)))
    print("named videos the archive does not hold:", sorted(used - videos)[:5], len(used - videos))
    if not arguments.paths:
        others = [path for path in assets if not path.endswith((".mp4", ".nwb"))]
        print("videos no file names:", sorted(videos - used)[:5], len(videos - used))
        print("assets that are neither NWB nor MP4:", others[:5], len(others))
    print("files with an acquisition series still channels first:", len(channels_first))


if __name__ == "__main__":
    main()
