"""
Write ``videos.tsv``: one row for every combined video of EMBER Dandiset 000463 and the segments it replaced.

The segments are read from Dandiset 000528, which keeps the original files of 000463 under
``sourcedata/raw/mouse_food_sniff_source/``, and each combined video is probed where the archive stores it, so
that a row holds what the archive serves and not what a run of ``reencode_videos.py`` reported. 000528 is
embargoed, so listing it needs an owner's API key in ``EMBER_DANDI_API_KEY``. Needs ``ffprobe``. Run from the
repository root:

    python gao-shepherd-2026/code/dandiset-000463/video_table.py
"""

import concurrent.futures
import csv
import json
import pathlib
import subprocess

import archive

TABLES = pathlib.Path(__file__).resolve().parents[2] / "dandiset-000463"
DANDISET = "000463"
ORIGINALS = "000528"
FOLDER = "sourcedata/raw/mouse_food_sniff_source/"
PROBED = "codec_name,profile,pix_fmt,width,height,r_frame_rate,nb_frames,duration"
PROBES = 8
# The originals are raw frames of 480 by 480 pixels in one of three layouts, told apart by the bytes a frame takes.
RAW_FORMATS = {"8-bit with a grey palette": 230400, "I420": 345600, "24-bit BGR": 691200}


def probe(url: str, /) -> dict:
    """What the video stream of a file says of itself, read over HTTP from the start of the file."""
    command = ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", f"stream={PROBED}", "-of", "json"]
    answer = subprocess.run([*command, url], check=True, capture_output=True, text=True, timeout=300)
    stream = json.loads(answer.stdout)["streams"][0]
    return stream


def folder_of(path: str, /) -> str:
    return str(pathlib.PurePosixPath(path).parent)


def raw_format(*, segment_bytes: int, frames: int) -> str:
    """The layout of the original frames, from how many bytes of the segments there are for each frame."""
    each = segment_bytes / frames
    name = min(RAW_FORMATS, key=lambda name: abs(RAW_FORMATS[name] - each))
    return name if abs(RAW_FORMATS[name] - each) < 0.01 * each else "unknown"


def pose_frames() -> dict[str, str]:
    """The rows of pose estimation of each session, from ``audit.tsv`` where that has been written."""
    table = TABLES / "audit.tsv"
    if not table.exists():
        return {}
    with table.open(newline="") as file:
        rows = {row["path"].removesuffix(".nwb"): row["pose_frames"] for row in csv.DictReader(file, delimiter="\t")}
    return rows


def main() -> None:
    segments: dict[str, list[dict]] = {}
    for asset in archive.list_assets(ORIGINALS, glob=f"{FOLDER}*.avi"):
        segments.setdefault(folder_of(asset["path"].removeprefix(FOLDER)), []).append(asset)
    videos = {folder_of(asset["path"]): asset for asset in archive.list_assets(DANDISET, glob="*.mp4", metadata=True)}
    urls = {
        folder: next(link for link in asset["metadata"]["contentUrl"] if "/blobs/" in link)
        for folder, asset in videos.items()
    }
    with concurrent.futures.ThreadPoolExecutor(max_workers=PROBES) as pool:
        streams = dict(zip(urls, pool.map(probe, urls.values())))

    rows = []
    pose = pose_frames()
    for folder in sorted(segments):
        row = {
            "session": folder,
            "segments": len(segments[folder]),
            "segment_bytes": sum(asset["size"] for asset in segments[folder]),
        }
        if folder in videos:
            asset, stream = videos[folder], streams[folder]
            row.update(
                {
                    "video": asset["path"],
                    "video_asset": asset["asset_id"],
                    "video_bytes": asset["size"],
                    "video_sha256": asset["metadata"]["digest"]["dandi:sha2-256"],
                    "frames": int(stream["nb_frames"]),
                    "pose_frames": pose.get(folder, "n/a"),
                    "segment_format": raw_format(segment_bytes=row["segment_bytes"], frames=int(stream["nb_frames"])),
                    "frame_rate": stream["r_frame_rate"],
                    "seconds": f"{float(stream['duration']):.6g}",
                    "codec": f"{stream['codec_name']} {stream['profile']} {stream['pix_fmt']}",
                    "size": f"{stream['width']}x{stream['height']}",
                }
            )
        rows.append(row)
    columns = list(dict.fromkeys(column for row in rows for column in row))
    with (TABLES / "videos.tsv").open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=columns, delimiter="\t", lineterminator="\n", restval="n/a")
        writer.writeheader()
        writer.writerows(rows)

    done = [row for row in rows if "video" in row]
    before, after = sum(row["segment_bytes"] for row in done), sum(row["video_bytes"] for row in done)
    print(f"{len(rows)} sessions with segments in {ORIGINALS}, {len(done)} with a combined video in {DANDISET}")
    print(f"those {len(done)}: {before / 1e9:.1f} GB of segments, {after / 1e9:.2f} GB of video")
    print(f"combined videos without segments in {ORIGINALS}: {sorted(set(videos) - set(segments))}")


if __name__ == "__main__":
    main()
