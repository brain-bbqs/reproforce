"""
Compare every replaced NWB file of EMBER Dandiset 000463 with the file it replaced.

``assets_original.tsv`` pins the files as they were before any was replaced and ``assets.tsv`` pins them as they
are now. For each path in both, this script walks the two HDF5 trees and writes one row of
``replacement_check.tsv``: how many datasets and attributes it compared and every difference it did not expect.
The differences it expects are those ``repackage.py`` makes:

- ``acquisition/AnalogInput/data`` and ``acquisition/DigitalInput/data`` hold the same values with time first;
- the descriptions of those two series say "Column" where they said "Row", and name only the channels held;
- the ``ImageSeries`` names its video files with forward slashes, or names the one combined video from frame 0
  with a time for every frame in place of a time for every segment;
- ``file_create_date`` has one more entry;
- a file with laser pulses has the two tables of ``add_stimulation_events.py`` under ``intervals``, whose times
  this script derives again from the laser channel of the original file.

The original files are no longer assets of the Dandiset, so the comparison needs them in the cache of
``foodsniff.dandiset`` already; a file missing from it is reported as not compared. Run from the repository root:

    PYTHONPATH=gao-shepherd-2026/code python gao-shepherd-2026/dandiset-000463/compare_replaced.py
"""

import pathlib

import h5py
import numpy
import repackage

import foodsniff.capsule
import foodsniff.dandiset
import foodsniff.nwb

HERE = pathlib.Path(__file__).resolve().parent
SERIES_DATA = tuple(f"/acquisition/{name}/data" for name in repackage.SERIES)
SERIES_GROUPS = tuple(f"/acquisition/{name}" for name in repackage.SERIES)
VIDEO_CLOCK = ("timestamps", "starting_time")
TRAINS, PULSES = "/intervals/optogenetic_stimulation", "/intervals/optogenetic_pulses"
LASER_CHANNEL = 1
TRAIN_BREAK, LONGEST_INTERVAL = 1.5, 0.5


def members(file: h5py.File, /) -> dict[str, h5py.HLObject]:
    """Every group and dataset of a file by its path, links followed once."""
    found = {"/": file}

    def note(name: str, item: h5py.HLObject) -> None:
        found[f"/{name}"] = item

    file.visititems(note)
    return found


def comparable(file: h5py.File, values: object, /) -> numpy.ndarray:
    """Values with each object reference replaced by the path it points to, so that two files can be compared."""
    values = numpy.asarray(values)
    if values.dtype.kind == "O" and values.size and isinstance(values.flat[0], h5py.Reference):
        values = numpy.array([file[reference].name for reference in values.flat], dtype=object).reshape(values.shape)
    return values


def same(first: numpy.ndarray, second: numpy.ndarray, /) -> bool:
    first, second = numpy.asarray(first), numpy.asarray(second)
    if first.shape != second.shape or first.dtype != second.dtype:
        return False
    if first.dtype.kind in "fc":
        return bool(numpy.array_equal(first, second, equal_nan=True))
    return bool(numpy.array_equal(first, second))


def image_series(file: h5py.File, /) -> str | None:
    paths = [f"/acquisition/{name}" for name in file["acquisition"] if "external_file" in file["acquisition"][name]]
    return paths[0] if paths else None


def compare(*, original_path: pathlib.Path, replaced_path: pathlib.Path) -> dict:
    """Counts of what was compared and a list of the differences ``repackage.py`` does not account for."""
    differences = []
    with h5py.File(original_path, "r") as original, h5py.File(replaced_path, "r") as replaced:
        before, after = members(original), members(replaced)
        video = image_series(original)
        clock = {f"{video}/{name}" for name in VIDEO_CLOCK} if video else set()
        stimulation = stimulation_row(original=original, replaced=replaced)
        events = {path for path in after if path == "/intervals" or path.startswith((f"{TRAINS}/", f"{PULSES}/"))}
        events |= {TRAINS, PULSES}
        expected = clock | (events if stimulation["stimulation_pulses"] != "n/a" else set())
        differences += [f"missing {path}" for path in sorted(set(before) - set(after) - clock)]
        differences += [f"added {path}" for path in sorted(set(after) - set(before) - expected)]
        differences += stimulation.pop("problems")
        datasets = attributes = 0
        for path in sorted(set(before) & set(after)):
            old, new = before[path], after[path]
            for name in sorted(set(old.attrs) | set(new.attrs)):
                attributes += 1
                if name not in old.attrs or name not in new.attrs:
                    differences.append(f"attribute {path}@{name} on one side only")
                    continue
                first = comparable(original, old.attrs[name])
                second = comparable(replaced, new.attrs[name])
                if path in SERIES_GROUPS and name == "description":
                    shape = new["data"].shape
                    first = numpy.asarray(repackage.corrected_description(str(first), shape=shape))
                    second = numpy.asarray(str(second))
                if path == f"{video}/external_file" and name == "starting_frame":
                    continue
                if path in clock:
                    # The video's times are written anew, with ``interval`` as the 32-bit integer of the schema.
                    first, second = numpy.asarray(first.tolist()), numpy.asarray(second.tolist())
                if not same(first, second):
                    differences.append(f"attribute {path}@{name}")
            if not isinstance(old, h5py.Dataset):
                continue
            datasets += 1
            if path == "/file_create_date":
                dates_before, dates_after = list(old[()]), list(new[()])
                if dates_after[: len(dates_before)] != dates_before or len(dates_after) != len(dates_before) + 1:
                    differences.append("file_create_date")
                continue
            if path in clock or path == f"{video}/external_file":
                continue
            first, second = comparable(original, old[()]), comparable(replaced, new[()])
            if path in SERIES_DATA and first.ndim == 2:
                first = first.T if first.shape[0] < first.shape[1] else first
                if new.shape[0] < new.shape[1]:
                    differences.append(f"{path} still has channels first")
            if not same(first, second):
                differences.append(f"dataset {path}")
        row = {"datasets_compared": datasets, "attributes_compared": attributes}
        row.update(video_row(original=original, replaced=replaced, series=video))
        row.update(stimulation)
    row["differences"] = "; ".join(differences) if differences else "none"
    return row


def stimulation_row(*, original: h5py.File, replaced: h5py.File) -> dict:
    """How many laser trains and pulses the replaced file tabulates, and how that departs from the original's laser.

    The pulses are found again here, in the laser channel of the original file: each must be a row of the table of
    pulses, and the table of trains must cut them where they pause and nowhere else.
    """
    row = {"stimulation_trains": "n/a", "stimulation_pulses": "n/a", "problems": []}
    digital = original.get("acquisition/DigitalInput")
    data = foodsniff.nwb.time_first(digital["data"][()]) if digital is not None else numpy.empty((0, 0))
    if data.shape[1] <= LASER_CHANNEL:
        return row
    steps = numpy.diff(data[:, LASER_CHANNEL].astype(numpy.int8))
    rate, start = float(digital["starting_time"].attrs["rate"]), float(digital["starting_time"][()])
    rises = start + (numpy.flatnonzero(steps == 1) + 1) / rate
    falls = start + (numpy.flatnonzero(steps == -1) + 1) / rate
    if len(rises) == 0:
        return row
    row["stimulation_pulses"] = len(rises)
    if TRAINS not in replaced or PULSES not in replaced:
        row["problems"].append("laser pulses without tables of them")
        return row
    trains, pulses = replaced[TRAINS], replaced[PULSES]
    row["stimulation_trains"] = len(trains["start_time"])
    if not (numpy.array_equal(pulses["start_time"][()], rises) and numpy.array_equal(pulses["stop_time"][()], falls)):
        row["problems"].append("the table of pulses is not the laser's rises and falls")
        return row
    intervals = numpy.diff(rises)
    beside = [
        min(intervals[max(k - 1, 0) : k].tolist() + intervals[k + 1 : k + 2].tolist(), default=numpy.inf)
        for k in range(len(intervals))
    ]
    pauses = [k for k, gap in enumerate(intervals) if gap > LONGEST_INTERVAL or gap > TRAIN_BREAK * beside[k]]
    first = numpy.array([0, *(k + 1 for k in pauses)])
    last = numpy.concatenate([first[1:] - 1, [len(rises) - 1]])
    checks = {
        "start_time": numpy.array_equal(trains["start_time"][()], rises[first]),
        "stop_time": numpy.array_equal(trains["stop_time"][()], falls[last]),
        "number_of_pulses": numpy.array_equal(trains["number_of_pulses"][()], last - first + 1),
        "train of each pulse": numpy.array_equal(
            pulses["train"][()], numpy.repeat(numpy.arange(len(first)), last - first + 1)
        ),
        "pulse_width": numpy.allclose(
            trains["pulse_width"][()], [numpy.median(falls[a : b + 1] - rises[a : b + 1]) for a, b in zip(first, last)]
        ),
        "pulse_frequency": numpy.allclose(
            trains["pulse_frequency"][()], (last - first) / (rises[last] - rises[first]), equal_nan=True
        ),
    }
    row["problems"] += [f"the table of trains differs in {name}" for name, good in checks.items() if not good]
    return row


def video_row(*, original: h5py.File, replaced: h5py.File, series: str | None) -> dict:
    """What the ``ImageSeries`` names before and after, and whether its clock matches the pose estimation's."""
    row = {"video_files_before": "n/a", "video_file": "n/a", "video_times": "n/a", "video_clock_matches_pose": "n/a"}
    if series is None:
        return row
    names = [foodsniff.nwb.text(name) for name in replaced[series]["external_file"][()]]
    row["video_files_before"] = len(original[series]["external_file"])
    row["video_file"] = names[0] if len(names) == 1 else f"{len(names)} files"
    if "timestamps" not in replaced[series]:
        row["video_times"] = f"rate {float(replaced[series]['starting_time'].attrs['rate']):g} Hz"
        return row
    times = replaced[series]["timestamps"][()]
    row["video_times"] = len(times)
    pose = replaced.get(f"{foodsniff.nwb.POSE_GROUP}/PoseEstimationSeriesN0/timestamps")
    if pose is not None:
        shared = min(len(times), len(pose))
        row["video_clock_matches_pose"] = bool(numpy.array_equal(times[:shared], pose[:shared]))
    return row


def main() -> None:
    cache = foodsniff.dandiset.cache_directory()
    originals = {row["path"]: row for row in foodsniff.dandiset.read_manifest(HERE / "assets_original.tsv")}
    rows = []
    for current in foodsniff.dandiset.read_manifest(HERE / "assets.tsv"):
        original = originals[current["path"]]
        row = {"path": current["path"], "original_sha256": original["sha256"], "sha256": current["sha256"]}
        if current["sha256"] == original["sha256"]:
            row["compared"] = "not replaced"
        elif not (cache / original["sha256"]).exists():
            row["compared"] = "original not in the cache"
        else:
            row["compared"] = "yes"
            row.update(
                compare(
                    original_path=cache / original["sha256"],
                    replaced_path=foodsniff.dandiset.fetch_asset(current),
                )
            )
        rows.append(row)
    columns = list(dict.fromkeys(column for row in rows for column in row))
    rows = [{column: row.get(column, "n/a") for column in columns} for row in rows]
    foodsniff.capsule.write_table(rows, path=HERE / "replacement_check.tsv")
    replaced = [row for row in rows if row["compared"] == "yes"]
    clean = sum(row["differences"] == "none" for row in replaced)
    print(f"{len(rows)} files, {len(replaced)} compared with their original, {clean} with no unexpected difference")


if __name__ == "__main__":
    main()
