"""
Combine the video segments of one session of EMBER Dandiset 000463 into one efficiently encoded video.

The Dandiset stores each session's bottom-view video as raw I420 frames in up to twelve AVI segments, about 6 GB
a minute, whose container claims 60 frames a second where the camera ran at 300. This script downloads the
segments of one session, checks each against its SHA-256, and writes one MP4:

- H.264 High profile, 4:2:0, constant rate factor 13, a key frame every 300 frames, so that any second can be
  reached without decoding the ones before it;
- 300 frames a second, so that the time of a frame in the file is its time in the session;
- the index at the start of the file (``faststart``), so that a browser can play it as it streams.

It then checks that the MP4 holds as many frames as the segments together, and rewrites the session's NWB file with
``repackage.py`` so that its ImageSeries names the MP4. The original segments must already be held by EMBER Dandiset
000696 (see ``backup_videos.py``), and the script refuses to go on if they are not.

Nothing is changed in the archive unless asked: ``--upload`` adds the MP4 to 000463, and ``--replace`` also replaces
the NWB file and removes the segments from 000463, in that order, so that a run that stops part way leaves the
Dandiset consistent and can be run again. Both need the ``dandi`` package and an owner's API key in
``EMBER_DANDI_API_KEY``. ffmpeg and ffprobe must be on the ``PATH``. Run from the repository root:

    python gao-shepherd-2026/code/dandiset-000463/reencode_videos.py sub-X/sub-X_ses-Y_image --work /scratch/videos
"""

import argparse
import concurrent.futures
import datetime
import hashlib
import json
import pathlib
import re
import shutil
import subprocess
import urllib.request

import archive
import repackage

DANDISET = "000463"
BACKUP = "000696"
FRAME_RATE = 300
ENCODING = ["-c:v", "libx264", "-preset", "medium", "-crf", "13", "-pix_fmt", "yuv420p", "-g", "300"]
CONTAINER = ["-movflags", "+faststart"]
SEGMENT = re.compile(r"_external_file_(\d+)\.avi$")
CHUNK = 1 << 22
DOWNLOADS = 6
REPLACED_FIELDS = (*archive.SERVER_FIELDS, "digest", "contentSize", "dateModified", "blobDateModified")


def frame_count(path: pathlib.Path, /, *, count_packets: bool) -> int:
    """The number of video frames of a file, from its index, or counted where the index is not to be relied on."""
    entry = "nb_read_packets" if count_packets else "nb_frames"
    command = ["ffprobe", "-v", "error", "-select_streams", "v:0", *(["-count_packets"] if count_packets else [])]
    command += ["-show_entries", f"stream={entry}", "-of", "csv=p=0", str(path)]
    count = int(subprocess.run(command, check=True, capture_output=True, text=True).stdout.strip())
    return count


def sha256_of(path: pathlib.Path, /) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        while chunk := file.read(CHUNK):
            digest.update(chunk)
    return digest.hexdigest()


def download(asset: dict, /, *, directory: pathlib.Path) -> pathlib.Path:
    """One asset, downloaded and checked against the SHA-256 the archive holds for it."""
    target = directory / pathlib.PurePosixPath(asset["path"]).name
    expected = asset["metadata"]["digest"]["dandi:sha2-256"]
    digest = hashlib.sha256()
    with urllib.request.urlopen(f"{archive.API}/assets/{asset['asset_id']}/download/", timeout=1800) as response:
        with target.open("wb") as file:
            while chunk := response.read(CHUNK):
                digest.update(chunk)
                file.write(chunk)
    if digest.hexdigest() != expected:
        raise RuntimeError(f"{asset['path']} does not have the SHA-256 the archive holds for it")
    return target


def encode(segments: list[pathlib.Path], /, *, target: pathlib.Path) -> None:
    """The segments, in order, as one MP4 at the camera's frame rate."""
    listing = target.with_suffix(".txt")
    listing.write_text("".join(f"file '{segment.resolve()}'\n" for segment in segments))
    command = ["ffmpeg", "-v", "error", "-y", "-r", str(FRAME_RATE), "-f", "concat", "-safe", "0", "-i", str(listing)]
    subprocess.run([*command, *ENCODING, *CONTAINER, str(target)], check=True)
    listing.unlink()


def video_metadata(segment: dict, /, *, path: str) -> dict:
    """The asset metadata of the combined video: that of a segment, for the session it names."""
    kept = ("schemaKey", "schemaVersion", "wasGeneratedBy", "wasAttributedTo")
    metadata = {key: segment[key] for key in kept if key in segment}
    metadata.update({"path": path, "encodingFormat": "video/mp4"})
    return metadata


def nwb_metadata(existing: dict, /) -> dict:
    """The asset metadata of a rewritten NWB file: that of the file it replaces, less what its content decides."""
    metadata = {key: value for key, value in existing.items() if key not in REPLACED_FIELDS}
    now = datetime.datetime.now().astimezone().isoformat()
    metadata.update({"dateModified": now, "blobDateModified": now})
    return metadata


def process(folder: str, /, *, work: pathlib.Path, upload: bool, replace: bool) -> dict:
    """One session, from its segments in the archive to its record of what was written."""
    segments = archive.list_assets(DANDISET, glob=f"{folder}/*.avi", metadata=True)
    segments.sort(key=lambda asset: int(SEGMENT.search(asset["path"]).group(1)))
    if not segments:
        raise SystemExit(f"{DANDISET} holds no video segments under {folder}")
    backed = {asset["path"]: asset["blob"] for asset in archive.list_assets(BACKUP, glob=f"{folder}/*.avi")}
    unsaved = [asset["path"] for asset in segments if backed.get(asset["path"]) != asset["blob"]]
    if unsaved:
        raise SystemExit(f"{BACKUP} does not hold {unsaved[0]}; run backup_videos.py first")
    (nwb,) = archive.list_assets(DANDISET, glob=f"{folder}.nwb", metadata=True)

    directory = work / folder
    if directory.exists():
        shutil.rmtree(directory)
    directory.mkdir(parents=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=DOWNLOADS) as pool:
        local = list(pool.map(lambda asset: download(asset, directory=directory), segments))
    name = SEGMENT.sub("_external_file_0.mp4", pathlib.PurePosixPath(segments[0]["path"]).name)
    video = directory / name
    encode(local, target=video)
    frames = sum(frame_count(segment, count_packets=False) for segment in local)
    encoded = frame_count(video, count_packets=True)
    if encoded != frames:
        raise RuntimeError(f"{video} holds {encoded} frames where the segments hold {frames}")
    for segment in local:
        segment.unlink()

    original = download(nwb, directory=directory)
    corrected = directory / "corrected" / original.name
    relative = f"{pathlib.PurePosixPath(folder).name}/{name}"
    repackage.repackage(source_path=original, target_path=corrected, video=relative, frames=frames)
    record = {
        "session": folder,
        "segments": len(segments),
        "frames": frames,
        "original_bytes": sum(asset["size"] for asset in segments),
        "video": f"{folder}/{name}",
        "video_bytes": video.stat().st_size,
        "video_sha256": sha256_of(video),
        "nwb": nwb["path"],
        "nwb_bytes": corrected.stat().st_size,
        "nwb_sha256": sha256_of(corrected),
        "uploaded": False,
        "replaced": False,
    }

    if upload or replace:
        import dandi.dandiapi  # Imported here so that encoding alone does not need the dandi package.

        with dandi.dandiapi.DandiAPIClient(api_url=archive.API) as client:
            client.dandi_authenticate()
            dandiset = client.get_dandiset(DANDISET, "draft")
            present = archive.list_assets(DANDISET, glob=record["video"], metadata=True)
            same = present and present[0]["metadata"]["digest"].get("dandi:sha2-256") == record["video_sha256"]
            if not same:
                held = dandiset.get_asset(present[0]["asset_id"]) if present else None
                metadata = video_metadata(segments[0]["metadata"], path=record["video"])
                dandiset.upload_raw_asset(video, metadata, replace_asset=held)
            record["uploaded"] = True
            if replace:
                dandiset.upload_raw_asset(
                    corrected, nwb_metadata(nwb["metadata"]), replace_asset=dandiset.get_asset(nwb["asset_id"])
                )
                (now_video,) = archive.list_assets(DANDISET, glob=record["video"])
                (now_nwb,) = archive.list_assets(DANDISET, glob=nwb["path"])
                if now_video["size"] != record["video_bytes"] or now_nwb["size"] != record["nwb_bytes"]:
                    raise RuntimeError(f"{folder}: the archive does not hold what was uploaded")
                for asset in segments:
                    dandiset.get_asset(asset["asset_id"]).delete()
                record.update(
                    {"replaced": True, "video_asset": now_video["asset_id"], "nwb_asset": now_nwb["asset_id"]}
                )
        shutil.rmtree(directory)
    return record


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("session", help="The folder of a session's video segments, such as sub-X/sub-X_ses-Y_image")
    parser.add_argument("--work", type=pathlib.Path, required=True, help="A directory with room for the segments")
    parser.add_argument("--upload", action="store_true", help="Add the MP4 to the Dandiset")
    parser.add_argument("--replace", action="store_true", help="Also replace the NWB file and remove the segments")
    arguments = parser.parse_args()
    record = process(
        arguments.session.rstrip("/"), work=arguments.work, upload=arguments.upload, replace=arguments.replace
    )
    print(json.dumps(record))


if __name__ == "__main__":
    main()
