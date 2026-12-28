"""
Record, for every NWB file of EMBER Dandiset 000463, the facts the packaging review rests on.

Pins every NWB asset of the draft Dandiset in ``assets.tsv``, fetches each (10.5 GB in all, into the cache of
``foodsniff.dandiset``), and writes ``audit.tsv``, one row per file. Run from the repository root:

    PYTHONPATH=gao-shepherd-2026/code python gao-shepherd-2026/code/dandiset-000463/audit.py

``assets_original.tsv`` and ``audit_original.tsv`` are the same two tables of the files as they were before they
were replaced in the archive. ``README.md`` in this directory reads both audits.
"""

import pathlib

import h5py
import numpy

import foodsniff.capsule
import foodsniff.dandiset
import foodsniff.nwb
import foodsniff.sessions

TABLES = pathlib.Path(__file__).resolve().parents[2] / "dandiset-000463"
DANDISET = "000463"
POSE = foodsniff.nwb.POSE_GROUP


def layout(shape: tuple, /) -> str:
    if len(shape) == 1:
        return "time"
    return "channels x time" if shape[0] < shape[1] else "time x channels"


def spread(channel: numpy.ndarray, /) -> float:
    low, high = numpy.percentile(channel, [1, 99])
    return float(high - low)


def audit(path: pathlib.Path, /) -> dict:
    row = {}
    with h5py.File(path, "r") as file:
        subject = file["general/subject"]
        row["subject"] = foodsniff.nwb.text(subject["subject_id"][()])
        row["identifier"] = foodsniff.nwb.text(file["identifier"][()])
        row.update(foodsniff.sessions.describe(subject=row["subject"], identifier=row["identifier"]))
        row["age"] = foodsniff.nwb.text(subject["age"][()])
        row["sex"] = foodsniff.nwb.text(subject["sex"][()])
        acquisition = file["acquisition"]
        analog = acquisition.get("AnalogInput")
        digital = acquisition.get("DigitalInput")
        row["analog_layout"] = layout(analog["data"].shape) if analog else "n/a"
        row["analog_rate_hz"] = float(analog["starting_time"].attrs["rate"]) if analog else "n/a"
        row["thermistor_spread"] = row["second_analog_spread"] = row["second_analog_correlation"] = "n/a"
        if analog:
            data = foodsniff.nwb.time_first(analog["data"][()])
            row["thermistor_spread"] = spread(data[:, 0])
            if data.shape[1] > 1:
                step = max(1, len(data) // 200000)
                row["second_analog_spread"] = spread(data[:, 1])
                row["second_analog_correlation"] = float(numpy.corrcoef(data[::step, 0], data[::step, 1])[0, 1])
        row["digital_layout"] = layout(digital["data"].shape) if digital else "n/a"
        row["digital_channels"] = row["exposure_edges"] = row["laser_pulses"] = row["third_digital_pulses"] = "n/a"
        if digital:
            data = foodsniff.nwb.time_first(digital["data"][()])
            steps = numpy.diff(data.astype(numpy.int8), axis=0)
            rises = (steps == 1).sum(axis=0)
            row["digital_channels"] = data.shape[1]
            row["exposure_edges"] = int((steps[:, foodsniff.nwb.EXPOSURE_CHANNEL] == -1).sum())
            row["laser_pulses"] = int(rises[1])
            row["third_digital_pulses"] = int(rises[2]) if data.shape[1] > 2 else "n/a"
        videos = [name for name in acquisition if name not in ("AnalogInput", "DigitalInput")]
        row["video_files"] = row["video_paths_with_backslash"] = row["video_timestamps"] = "n/a"
        row["video_format"] = "n/a"
        if videos:
            series = acquisition[videos[0]]
            names = [foodsniff.nwb.text(name) for name in series["external_file"][()]]
            row["video_files"] = len(names)
            row["video_format"] = "/".join(sorted({pathlib.PurePosixPath(name).suffix.lstrip(".") for name in names}))
            row["video_paths_with_backslash"] = sum("\\" in name for name in names)
            row["video_timestamps"] = int(series["timestamps"].shape[0]) if "timestamps" in series else "n/a"
        row["pose_frames"] = row["pose_clock"] = row["pose_dimensions"] = "n/a"
        if POSE in file:
            first = file[POSE]["PoseEstimationSeriesN0"]
            row["pose_frames"] = int(first["data"].shape[0])
            row["pose_clock"] = "timestamps" if "timestamps" in first else "rate"
            row["pose_dimensions"] = "x".join(str(int(size)) for size in file[POSE]["dimensions"][()].ravel())
    return row


def main() -> None:
    manifest = TABLES / "assets.tsv"
    foodsniff.dandiset.write_manifest(foodsniff.dandiset.list_assets(dandiset=DANDISET), path=manifest)
    files = foodsniff.dandiset.fetch(manifest)
    rows = [{"path": path, **audit(local)} for path, local in sorted(files.items())]
    foodsniff.capsule.write_table(rows, path=TABLES / "audit.tsv")


if __name__ == "__main__":
    main()
