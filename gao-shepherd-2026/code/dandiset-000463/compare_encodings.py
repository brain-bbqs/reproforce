"""
Measure what several encodings of one session's video keep, to choose the one for EMBER Dandiset 000463.

The script downloads the original AVI segments of one session from the staging Dandiset, which keeps them under
``sourcedata/raw/mouse_food_sniff_source/``, checks each against its SHA-256, encodes them together with each of
``ENCODINGS``, and prints for each the size, how many times smaller than the segments it is, and the PSNR and SSIM
of its luma against the segments' over every frame. ``--segments`` limits the comparison to the first segments of
the session. It needs ``ffmpeg`` with libx264 and, since the staging Dandiset is embargoed, an owner's API key in
``EMBER_DANDI_API_KEY``. Run from the repository root:

    python gao-shepherd-2026/code/dandiset-000463/compare_encodings.py sub-X/sub-X_ses-Y_image --work /scratch/videos
"""

import argparse
import pathlib
import re
import subprocess

import archive
import reencode_videos

STAGING = "000528"
FOLDER = "sourcedata/raw/mouse_food_sniff_source/"
SHARED = ["-pix_fmt", "yuv420p", "-g", "300", "-movflags", "+faststart"]
ENCODINGS = {
    "lossless": ["-c:v", "libx264", "-preset", "medium", "-qp", "0"],
    "crf 10": ["-c:v", "libx264", "-preset", "medium", "-crf", "10"],
    "crf 13": ["-c:v", "libx264", "-preset", "medium", "-crf", "13"],
    "crf 16": ["-c:v", "libx264", "-preset", "medium", "-crf", "16"],
    "crf 20": ["-c:v", "libx264", "-preset", "medium", "-crf", "20"],
}
# Both videos as grey frames on one clock of 300 frames a second, then PSNR and SSIM frame against frame.
MEASURE = (
    "[0:v]format=gray,settb=AVTB,setpts=N/300/TB,split[a][c];"
    "[1:v]format=gray,settb=AVTB,setpts=N/300/TB,split[b][d];[a][b]psnr;[c][d]ssim"
)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("session", help="The folder of a session's video segments, such as sub-X/sub-X_ses-Y_image")
    parser.add_argument("--work", type=pathlib.Path, required=True, help="A directory with room for the segments")
    parser.add_argument("--segments", type=int, default=None, help="Compare only this many of the first segments")
    arguments = parser.parse_args()
    directory = arguments.work / arguments.session
    directory.mkdir(parents=True, exist_ok=True)

    assets = archive.list_assets(STAGING, glob=f"{FOLDER}{arguments.session}/*.avi", metadata=True)
    assets.sort(key=lambda asset: int(reencode_videos.SEGMENT.search(asset["path"]).group(1)))
    assets = assets[: arguments.segments]
    segments = [reencode_videos.download(asset, directory=directory) for asset in assets]
    original = sum(segment.stat().st_size for segment in segments)
    listing = directory / "segments.txt"
    listing.write_text("".join(f"file '{segment.resolve()}'\n" for segment in segments))
    source = ["-r", str(reencode_videos.FRAME_RATE), "-f", "concat", "-safe", "0", "-i", str(listing)]

    print(f"{arguments.session}: {len(segments)} segments, {original / 1e6:.0f} MB")
    for name, options in ENCODINGS.items():
        target = directory / f"{name.replace(' ', '')}.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", *source, *options, *SHARED, str(target)], check=True)
        compared = ["-r", str(reencode_videos.FRAME_RATE), "-i", str(target), "-lavfi", MEASURE, "-f", "null", "-"]
        report = subprocess.run(["ffmpeg", "-v", "info", *source, *compared], capture_output=True, text=True).stderr
        psnr = re.search(r"PSNR y:(\S+).*?min:(\S+)", report)
        ssim = re.search(r"SSIM.*?All:(\S+)", report)
        size = target.stat().st_size
        print(
            f"{name:9s} {size / 1e6:8.1f} MB, {original / size:6.0f} times smaller, "
            f"PSNR mean {psnr.group(1)} dB and worst frame {psnr.group(2)} dB, SSIM {ssim.group(1)}"
        )
        target.unlink()
    for segment in segments:
        segment.unlink()
    listing.unlink()


if __name__ == "__main__":
    main()
