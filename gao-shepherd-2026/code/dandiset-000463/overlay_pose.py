"""
Draw the pose estimation of one frame over that frame of the archived video, for EMBER Dandiset 000463.

The picture shows whether the keypoints of an NWB file land on the mouse in the video the file names, which they
do only if the video is the right way up, at the right scale, and the pose is read from the right corner. The
script takes the frame nearest to ``--time`` on the clock of the pose estimation, reads that frame of the video
over HTTP, and draws the keypoints tracked with a likelihood above 0.8 twice: measured from the top left corner
of the image, and from the bottom left. It needs ``ffmpeg`` and ``matplotlib``. Run from the repository root:

    PYTHONPATH=gao-shepherd-2026/code python gao-shepherd-2026/code/dandiset-000463/overlay_pose.py \\
        sub-X/sub-X_ses-Y_image.nwb --time 10.4 --out overlay.png
"""

import argparse
import pathlib
import subprocess

import matplotlib
import numpy

import foodsniff.dandiset
import foodsniff.nwb

matplotlib.use("Agg")
import matplotlib.pyplot as pyplot  # noqa: E402

DANDISET = "000463"
SIDE = 480
LIKELIHOOD = 0.8
COLOURS = {"N": "#ff7f0e", "L": "#1f77b4", "R": "#2ca02c"}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("path", help="The path of an NWB file in the Dandiset")
    parser.add_argument("--time", type=float, required=True, help="A time in seconds on the clock of the pose")
    parser.add_argument("--out", type=pathlib.Path, required=True, help="Where to write the picture")
    arguments = parser.parse_args()
    (asset,) = foodsniff.dandiset.list_assets(dandiset=DANDISET, glob=arguments.path)
    (video,) = foodsniff.dandiset.list_assets(dandiset=DANDISET, glob=arguments.path.removesuffix(".nwb") + "/*.mp4")
    session = foodsniff.nwb.read_session(foodsniff.dandiset.fetch_asset(asset), acquisition=False)
    index = int(numpy.argmin(numpy.abs(session.pose_times - arguments.time)))
    select = ["-vf", f"select=eq(n\\,{index})", "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "gray", "-"]
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", video["url"], *select], capture_output=True).stdout
    frame = numpy.frombuffer(raw, dtype=numpy.uint8).reshape(SIDE, SIDE)

    figure, axes = pyplot.subplots(1, 2, figsize=(11, 5.6))
    for axis, corner in zip(axes, ("top left", "bottom left")):
        axis.imshow(frame, cmap="gray", vmin=0, vmax=120)
        for name, position in session.pose.items():
            if session.confidence[name][index] < LIKELIHOOD:
                continue
            x, y = position[index]
            axis.plot(x, y if corner == "top left" else SIDE - y, "o", markersize=4, color=COLOURS[name[0]])
        axis.set_title(f"frame {index}, pose measured from the {corner}", fontsize=9)
        axis.set_axis_off()
    figure.tight_layout()
    figure.savefig(arguments.out, dpi=110)
    print(f"frame {index} at {session.pose_times[index]:.4f} s of {arguments.path}, drawn in {arguments.out}")


if __name__ == "__main__":
    main()
