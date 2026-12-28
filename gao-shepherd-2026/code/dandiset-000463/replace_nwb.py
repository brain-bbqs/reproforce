"""
Replace, in EMBER Dandiset 000463, the NWB files that have no video with their corrected versions.

``reencode_videos.py --replace`` rewrites the NWB file of every session that has video segments. The sessions of
olfactory bulb photostimulation have none, so this script rewrites theirs with ``repackage.py`` alone. A file is
left alone once its acquisition arrays are stored with time first, so the script can be run again. It needs the
``dandi`` package and an owner's API key in ``EMBER_DANDI_API_KEY``. Run from the repository root:

    python gao-shepherd-2026/code/dandiset-000463/replace_nwb.py --work /scratch/nwb
"""

import argparse
import json
import pathlib

import archive
import dandi.dandiapi
import h5py
import reencode_videos
import repackage

DANDISET = "000463"


def needs_correction(path: pathlib.Path, /) -> bool:
    """Whether a file still stores an acquisition array with channels as its first axis."""
    with h5py.File(path, "r") as file:
        shapes = [file[f"acquisition/{name}/data"].shape for name in repackage.SERIES if f"acquisition/{name}" in file]
    channels_first = any(len(shape) == 2 and shape[0] < shape[1] for shape in shapes)
    return channels_first


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--work", type=pathlib.Path, required=True, help="A directory for the files in passing")
    arguments = parser.parse_args()
    arguments.work.mkdir(parents=True, exist_ok=True)

    assets = archive.list_assets(DANDISET, metadata=True)
    with_video = {
        str(pathlib.PurePosixPath(asset["path"]).parent) for asset in assets if not asset["path"].endswith(".nwb")
    }
    alone = [asset for asset in assets if asset["path"].endswith(".nwb") and asset["path"][:-4] not in with_video]
    with dandi.dandiapi.DandiAPIClient(api_url=archive.API) as client:
        client.dandi_authenticate()
        dandiset = client.get_dandiset(DANDISET, "draft")
        for asset in alone:
            original = reencode_videos.download(asset, directory=arguments.work)
            record = {"nwb": asset["path"], "replaced": False}
            if needs_correction(original):
                corrected = arguments.work / "corrected" / original.name
                repackage.repackage(source_path=original, target_path=corrected)
                dandiset.upload_raw_asset(
                    corrected,
                    reencode_videos.nwb_metadata(asset["metadata"]),
                    replace_asset=dandiset.get_asset(asset["asset_id"]),
                )
                record.update(
                    {
                        "replaced": True,
                        "nwb_bytes": corrected.stat().st_size,
                        "nwb_sha256": reencode_videos.sha256_of(corrected),
                    }
                )
                corrected.unlink()
            original.unlink()
            print(json.dumps(record), flush=True)


if __name__ == "__main__":
    main()
