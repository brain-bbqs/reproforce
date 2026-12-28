"""
Check the time of every video frame against the camera's exposure pulses, in NWB files of EMBER Dandiset 000463.

A frame is exposed at each falling edge of the first digital channel. For every file that ``assets.tsv`` pins with
both a video and that channel, this script compares the time the ``ImageSeries`` gives each frame with the time of
its edge, and counts the frames that lie past the last edge, whose times are those of the pose estimation. It then
lists the sessions whose frames and edges differ in number, with the interval at which the times run on past the
last edge. Run from the repository root:

    PYTHONPATH=gao-shepherd-2026/code python gao-shepherd-2026/code/dandiset-000463/check_video_times.py
"""

import pathlib

import h5py
import numpy

import foodsniff.dandiset
import foodsniff.nwb

TABLES = pathlib.Path(__file__).resolve().parents[2] / "dandiset-000463"


def main() -> None:
    files = foodsniff.dandiset.fetch(TABLES / "assets.tsv")
    checked = exact = frames = 0
    beyond, unequal = [], []
    for path, local in sorted(files.items()):
        with h5py.File(local, "r") as file:
            acquisition = file["acquisition"]
            videos = [acquisition[name] for name in acquisition if "external_file" in acquisition[name]]
            if not videos or "DigitalInput" not in acquisition or "timestamps" not in videos[0]:
                continue
            times = videos[0]["timestamps"][()]
            digital = acquisition["DigitalInput"]
            exposure = foodsniff.nwb.time_first(digital["data"][()])[:, foodsniff.nwb.EXPOSURE_CHANNEL]
            rate = float(digital["starting_time"].attrs["rate"])
            start = float(digital["starting_time"][()])
        edges = start + numpy.flatnonzero(numpy.diff(exposure.astype(numpy.int8)) == -1) / rate
        shared = min(len(times), len(edges))
        checked += 1
        frames += len(times)
        exact += bool(numpy.array_equal(times[:shared], edges[:shared]))
        if len(times) > len(edges):
            later = numpy.diff(times[shared - 1 :]) * 1e3
            between = float(numpy.median(numpy.diff(edges))) * 1e3
            beyond.append(len(times) - len(edges))
            unequal.append(
                f"{path}: {len(times)} frames, {len(edges)} edges {between:.3f} ms apart; "
                f"past the last, {later.min():.3f} to {later.max():.3f} ms"
            )
        elif len(times) < len(edges):
            unequal.append(f"{path}: {len(times)} frames, {len(edges)} edges")
    print(f"{checked} files with a video and an exposure channel, {frames} frames")
    print(f"every frame with an edge has the time of that edge, to the sample: {exact} of {checked} files")
    print(f"frames past the last edge: {sum(beyond)} in {len(beyond)} files")
    print("\n".join(unequal))


if __name__ == "__main__":
    main()
