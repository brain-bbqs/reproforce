"""
Set the times of a video's frames to those of the pose estimation, in NWB files of EMBER Dandiset 000463.

``repackage.py`` at first took the time of each frame from the falling edges of the camera's exposure channel, and
went on at the median interval where a video has more frames than the channel has edges. The pose estimation of
such a session carries other times past the last edge, so the video and the pose estimation disagreed there about
the same frames. ``repackage.py`` now takes the pose estimation's times. This script corrects a file that was
written before it did: it downloads the file, overwrites the ``timestamps`` of its ``ImageSeries`` and replaces
the asset. A file whose times agree already is left alone. ``replacement_check.tsv`` says which files disagree.
It needs the ``dandi`` package and an owner's API key in ``EMBER_DANDI_API_KEY``. Run from the repository root:

    python gao-shepherd-2026/code/dandiset-000463/align_video_times.py --work /scratch/nwb sub-X/sub-X_ses-Y_image.nwb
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


def align(path: pathlib.Path, /) -> int:
    """Overwrite the video's times with the pose estimation's, and return how many frames got another time."""
    with h5py.File(path, "r+") as file:
        acquisition = file["acquisition"]
        series = next(acquisition[name] for name in acquisition if "external_file" in acquisition[name])
        stamps = series["timestamps"]
        times = repackage.frame_times(file, frames=stamps.shape[0])
        changed = int((stamps[()] != times).sum())
        if changed:
            stamps[...] = times
    return changed


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("paths", nargs="+", help="Paths of NWB files in the Dandiset")
    parser.add_argument("--work", type=pathlib.Path, required=True, help="A directory for the files in passing")
    arguments = parser.parse_args()
    arguments.work.mkdir(parents=True, exist_ok=True)

    with dandi.dandiapi.DandiAPIClient(api_url=archive.API) as client:
        client.dandi_authenticate()
        dandiset = client.get_dandiset(DANDISET, "draft")
        for path in arguments.paths:
            (asset,) = archive.list_assets(DANDISET, glob=path, metadata=True)
            local = reencode_videos.download(asset, directory=arguments.work)
            record = {"nwb": path, "frames_changed": align(local), "replaced": False}
            if record["frames_changed"]:
                dandiset.upload_raw_asset(
                    local,
                    reencode_videos.nwb_metadata(asset["metadata"]),
                    replace_asset=dandiset.get_asset(asset["asset_id"]),
                )
                record.update(
                    {
                        "replaced": True,
                        "nwb_bytes": local.stat().st_size,
                        "nwb_sha256": reencode_videos.sha256_of(local),
                    }
                )
            local.unlink()
            print(json.dumps(record), flush=True)


if __name__ == "__main__":
    main()
