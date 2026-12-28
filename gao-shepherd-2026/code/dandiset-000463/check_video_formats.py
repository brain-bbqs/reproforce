"""
Check that an original video of EMBER Dandiset 000463 is encoded the right way up and how closely.

The original videos are raw frames in AVI in three layouts: I420, 8-bit with a palette, and 24-bit BGR, the last
two stored bottom row first. For each original named, this script downloads its first 45 MB from the staging
Dandiset, which keeps the originals under ``sourcedata/raw/mouse_food_sniff_source/``, and

- reads the first frames from the AVI's bytes by hand, with no video library, and reports the layout and whether
  an 8-bit palette is a plain grey ramp;
- encodes those frames as ``reencode_videos.py`` encodes a session;
- compares the hand-read frames with the encoded ones, upright and upside down, so that a flipped encoding shows;
- measures the PSNR of the luma of the encoded frames against the original's, with ffmpeg.

It needs ``ffmpeg`` with libx264 and, since the staging Dandiset is embargoed, an owner's API key in
``EMBER_DANDI_API_KEY``. Run from the repository root:

    python gao-shepherd-2026/code/dandiset-000463/check_video_formats.py --work /scratch/formats \\
        sub-X/sub-X_ses-Y_image/NAME_external_file_0.avi
"""

import argparse
import pathlib
import re
import struct
import subprocess
import urllib.request

import archive
import numpy
import reencode_videos

STAGING = "000528"
FOLDER = "sourcedata/raw/mouse_food_sniff_source/"
HEAD_BYTES = 45_000_000
FRAMES = 60
SIDE = 480


def hand_read(raw: bytes, /, *, frames: int) -> tuple[dict, numpy.ndarray]:
    """The layout of an AVI of raw frames and the luma of its first frames, top row first, from its bytes alone."""
    header = raw.index(b"strf") + 8
    _, width, height, _, bits, compression = struct.unpack("<IiiHH4s", raw[header : header + 20])
    layout = {"width": width, "height": height, "bits": bits, "compression": compression.strip(b"\0").decode()}
    palette = None
    if bits == 8:
        colours = struct.unpack("<I", raw[header + 32 : header + 36])[0] or 256
        palette = numpy.frombuffer(raw[header + 40 : header + 40 + 4 * colours], dtype=numpy.uint8).reshape(-1, 4)
        ramp = numpy.arange(len(palette))
        layout["palette is a grey ramp"] = bool(all((palette[:, channel] == ramp).all() for channel in range(3)))
    position = raw.index(b"movi") + 4
    lumas = []
    while len(lumas) < frames:
        tag, length = raw[position : position + 4], struct.unpack("<I", raw[position + 4 : position + 8])[0]
        data = raw[position + 8 : position + 8 + length]
        position += 8 + length + (length & 1)
        if tag[2:] not in (b"db", b"dc"):
            continue
        rows = abs(height)
        if compression == b"I420":
            luma = numpy.frombuffer(data[: width * rows], dtype=numpy.uint8).reshape(rows, width)
        elif bits == 8:
            stride = (width + 3) // 4 * 4
            luma = numpy.frombuffer(data, dtype=numpy.uint8).reshape(rows, stride)[:, :width]
            luma = luma[::-1] if height > 0 else luma
        else:
            stride = (3 * width + 3) // 4 * 4
            pixels = numpy.frombuffer(data, dtype=numpy.uint8).reshape(rows, stride)[:, : 3 * width]
            luma = pixels.reshape(rows, width, 3)[..., 1]
            luma = luma[::-1] if height > 0 else luma
        lumas.append(luma)
    return layout, numpy.stack(lumas)


def psnr(first: numpy.ndarray, second: numpy.ndarray, /) -> float:
    error = float(numpy.mean((first.astype(float) - second.astype(float)) ** 2))
    return float("inf") if error == 0 else float(10 * numpy.log10(255**2 / error))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("paths", nargs="+", help="Paths of original AVI files, as they were in the Dandiset")
    parser.add_argument("--work", type=pathlib.Path, required=True, help="A directory for the files in passing")
    arguments = parser.parse_args()
    arguments.work.mkdir(parents=True, exist_ok=True)
    rate = ["-r", str(reencode_videos.FRAME_RATE)]
    for path in arguments.paths:
        (asset,) = archive.list_assets(STAGING, glob=f"{FOLDER}{path}", metadata=True)
        store = next(link for link in asset["metadata"]["contentUrl"] if "/blobs/" in link)
        request = urllib.request.Request(store, headers={"Range": f"bytes=0-{HEAD_BYTES - 1}"})
        with urllib.request.urlopen(request, timeout=600) as response:
            raw = response.read()
        head = arguments.work / "head.avi"
        head.write_bytes(raw)
        layout, lumas = hand_read(raw, frames=FRAMES)
        print(path, layout)

        encoded = arguments.work / "head.mp4"
        frames = ["-frames:v", str(FRAMES)]
        source = [*rate, "-i", str(head)]
        subprocess.run(
            ["ffmpeg", "-v", "error", "-y", *source, *frames, *reencode_videos.ENCODING, str(encoded)], check=True
        )
        # An I420 original holds the luma the encoder keeps. The other layouts hold full-range grey, which the
        # encoder narrows to video range and the conversion back to grey widens again.
        stored_luma = layout["compression"] == "I420"
        raw_frames = ["-f", "rawvideo", "-pix_fmt", "yuv420p" if stored_luma else "gray", "-"]
        decoded = subprocess.run(["ffmpeg", "-v", "error", "-i", str(encoded), *raw_frames], capture_output=True).stdout
        decoded = numpy.frombuffer(decoded, dtype=numpy.uint8).reshape(FRAMES, -1)[:, : SIDE * SIDE]
        decoded = decoded.reshape(FRAMES, SIDE, SIDE)
        upright = numpy.mean([psnr(luma, frame) for luma, frame in zip(lumas, decoded)])
        flipped = numpy.mean([psnr(luma[::-1], frame) for luma, frame in zip(lumas, decoded)])
        print(f"    hand-read frames against the encoded ones: {upright:.1f} dB upright, {flipped:.1f} dB upside down")

        measure = ["-lavfi", "[0:v]format=yuv420p[a];[a][1:v]psnr=stats_file=-", "-f", "null", "-"]
        report = subprocess.run(
            ["ffmpeg", "-v", "error", *source, *rate, "-i", str(encoded), *frames, *measure],
            capture_output=True,
            text=True,
        ).stdout
        luma = [float(value) for value in re.findall(r"psnr_y:(\S+)", report)]
        print(f"    luma PSNR over {len(luma)} frames: mean {numpy.mean(luma):.1f} dB, worst {min(luma):.1f} dB")
        head.unlink()
        encoded.unlink()


if __name__ == "__main__":
    main()
