"""
Add the hand-nose distance, food sniffs and food labels to NWB files of EMBER Dandiset 000463.

The files hold the tracked keypoints of the nose and the hands, and nothing derived from them. This script adds:

- ``processing/behavior/hand_nose_distance``, to every file with pose estimation: the distance in pixels from the
  nose tip to the midpoint of the two hands, as the authors' published code computes it, on the clock of the pose
  estimation, and NaN in the frames whose tracking that code does not trust;
- ``intervals/food_handling``, to the files the authors set a food-handling window for: that window, and for the
  thermistor mice the authors' label of the food in hand;
- ``intervals/food_sniff_estimates``, to those files: the food sniffs that the published detection finds inside the
  window (``foodsniff.kinematics``). These are initial estimates. They are not the events the paper analysed, and
  a file in whose window the detection finds none has no such table;
- ``intervals/food_sniffs_published`` and ``intervals/food_sniffs_figure_1``, to the files the authors deposited
  events for: the food sniffs of their per-video event files, and those of their table for Fig. 1 with the start of
  the inspiration each is paired with;
- ``intervals/trials``, to the files of the food-novelty mice whose identifiers name the food: one row for the
  recording, with the food, the day, which day of that food it is for the mouse, and whether that is the first.

The windows and the authors' events come from ``../../annotations/`` (their Zenodo deposit, 10.5281/zenodo.18634310,
CC-BY-4.0), and the food and day from the identifiers that ``../../dandiset-000463/audit.tsv`` lists. The detection
needs the hand-set window: run over a whole recording it finds a third of what it finds inside the windows, so a
file without a window gets no estimates.

Nothing else in a file changes. A file whose additions are those this script would write is left alone, so the script
can be run again; additions that differ are written anew. It needs the ``dandi`` and ``pynwb`` packages and an
owner's API key in ``EMBER_DANDI_API_KEY``. Run from the repository root, for every NWB file or for those named:

    PYTHONPATH=gao-shepherd-2026/code python gao-shepherd-2026/code/dandiset-000463/add_behaviour.py --work /scratch/nwb
"""

import argparse
import collections
import datetime
import pathlib

import h5py
import in_place
import numpy
import pynwb
import pynwb.epoch

import foodsniff.capsule
import foodsniff.kinematics
import foodsniff.nwb
import foodsniff.sessions

TABLES = pathlib.Path(__file__).resolve().parents[2] / "dandiset-000463"
DEPOSIT = "the authors' deposit (Zenodo 10.5281/zenodo.18634310, CC-BY-4.0)"
DISTANCE = "processing/behavior/hand_nose_distance"
HANDLING = "intervals/food_handling"
ESTIMATES = "intervals/food_sniff_estimates"
PUBLISHED = "intervals/food_sniffs_published"
FIGURE_1 = "intervals/food_sniffs_figure_1"
TRIALS = "intervals/trials"
ADDITIONS = (DISTANCE, HANDLING, ESTIMATES, PUBLISHED, FIGURE_1, TRIALS)
NOVELTY_COHORT = "food-novelty"
FOODS = {"seed": "sunflower seed", "pellet": "pellet"}
INSTANT = (
    "start_time is the time of the sniff, in seconds on the clock of {clock}. A sniff is an instant "
    "here, and stop_time is one video frame later only because a row of this table needs a span."
)
FRAME_RATE = 300.0


def events_by_path(name: str, /) -> dict[str, list[dict]]:
    rows = collections.defaultdict(list)
    for row in foodsniff.capsule.read_table(foodsniff.capsule.ANNOTATIONS / name):
        rows[row["path"]].append(row)
    return rows


def novelty_labels() -> dict[str, dict]:
    """The food, day and day of exposure of each recording of a food-novelty mouse whose identifier names the food.

    The day of exposure is the rank of a recording's day among the days on which the mouse's identifiers name the
    same food, so the first day a food is named is 1.
    """
    named = []
    for row in foodsniff.capsule.read_table(TABLES / "audit.tsv"):
        if row["cohort"] == NOVELTY_COHORT and row["food"] in FOODS and row["day"] != "n/a":
            named.append({"path": row["path"], "subject": row["subject"], "food": row["food"], "day": int(row["day"])})
    days = collections.defaultdict(set)
    for row in named:
        days[row["subject"], row["food"]].add(row["day"])
    labels = {}
    for row in named:
        exposure = sorted(days[row["subject"], row["food"]]).index(row["day"]) + 1
        labels[row["path"]] = {"food": FOODS[row["food"]], "day": row["day"], "food_exposure_day": exposure}
    return labels


def instants(
    *, name: str, description: str, times: list[float], frame: float, clock: str = "the pose estimation"
) -> pynwb.epoch.TimeIntervals:
    """A table of events that have a time and no duration, each given the span of one video frame."""
    table = pynwb.epoch.TimeIntervals(name=name, description=f"{description} {INSTANT.format(clock=clock)}")
    for time in times:
        table.add_interval(start_time=float(time), stop_time=float(time) + frame)
    return table


def pose_rate(local: pathlib.Path, /) -> float | None:
    """The rate of the pose estimation where it has no timestamps of its own."""
    with h5py.File(local, "r") as file:
        group = file[foodsniff.nwb.POSE_GROUP]
        first = group[sorted(name for name in group if name.startswith(foodsniff.nwb.SERIES_PREFIX))[0]]
        rate = float(first["starting_time"].attrs["rate"]) if "timestamps" not in first else None
    return rate


def deposited(*, path: str, sources: dict, frame: float, clock: str) -> list:
    """The tables of the authors' own food sniffs for the file at ``path``, where they deposited any."""
    tables = []
    events = sorted(sources["published"].get(path, []), key=lambda row: float(row["sniff_time_s"]))
    if events:
        published = instants(
            name=PUBLISHED.rsplit("/", 1)[1],
            description=f"Food sniffs as the authors' event file of this video lists them, from {DEPOSIT}.",
            times=[float(row["sniff_time_s"]) for row in events],
            frame=frame,
            clock=clock,
        )
        published.add_column(
            name="amplitude",
            description="The amplitude the authors' event file gives for the sniff, in pixels.",
            data=[float(row["amplitude_px"]) for row in events],
        )
        tables.append(published)
    events = sorted(sources["figure_1"].get(path, []), key=lambda row: float(row["sniff_time_s"]))
    if events:
        figure = instants(
            name=FIGURE_1.rsplit("/", 1)[1],
            description=(
                "The food sniffs of this recording among the 344 of Fig. 1 of the paper, from the authors' table of "
                f"them in {DEPOSIT}."
            ),
            times=[float(row["sniff_time_s"]) for row in events],
            frame=frame,
            clock=clock,
        )
        figure.add_column(
            name="inspiration_start_time",
            description="The start of the inspiration the authors pair with the sniff, in seconds.",
            data=[float(row["inspiration_start_s"]) for row in events],
        )
        tables.append(figure)
    return tables


def handling_table(window: dict, /) -> pynwb.epoch.TimeIntervals:
    """The food-handling window the authors set for a video, with their label of the food where they give one."""
    handling = pynwb.epoch.TimeIntervals(
        name=HANDLING.rsplit("/", 1)[1],
        description=(
            "The span of the recording in which the mouse handles food, as the authors set it by hand for "
            f"this video. From {DEPOSIT}; the recording itself does not mark it."
        ),
    )
    labelled = window["food"] != "n/a"
    if labelled:
        handling.add_column(
            name="food_label",
            description=(
                "The food in hand, as the authors' table of inspirations labels the breaths of this span: "
                "P pellet, S seed, N none. The deposit does not explain F."
            ),
        )
    handling.add_interval(
        start_time=float(window["start_s"]),
        stop_time=float(window["end_s"]),
        **({"food_label": window["food"]} if labelled else {}),
    )
    return handling


def additions(
    *, session: foodsniff.nwb.Session, rate: float | None, path: str, sources: dict
) -> tuple[pynwb.TimeSeries | None, list]:
    """The distance series and the tables that belong in the file at ``path`` of the Dandiset.

    ``rate`` is that of the pose estimation, or nothing where it has timestamps, which the series then takes. A
    file without pose estimation gets no series, and only what the authors deposited for it.
    """
    window = sources["windows"].get(path)
    if not session.has_pose:
        tables = [handling_table(window)] if window else []
        tables += deposited(path=path, sources=sources, frame=1 / FRAME_RATE, clock="the acquisition channels")
        return None, tables
    times = session.pose_times
    frame = float(numpy.median(numpy.diff(times)))
    distance = foodsniff.kinematics.raw_distance(session.pose)
    distance[~foodsniff.kinematics.trusted(session.confidence)] = numpy.nan
    clock = {"timestamps": pynwb.H5DataIO(times, compression="gzip")}
    if rate is not None:
        clock = {"starting_time": float(times[0]), "rate": rate}
    series = pynwb.TimeSeries(
        name=DISTANCE.rsplit("/", 1)[1],
        description=(
            "Distance from the tip of the nose (keypoint N0) to the midpoint of the two hands, each hand the mean "
            "of two tracked joints (L3b and L4b, R3b and R4b), in pixels of the video frame. Computed from the pose "
            "estimation of this file as the published code of the paper computes it (Zenodo "
            "10.5281/zenodo.18634310). NaN in the frames whose tracking that code does not trust: the likelihood "
            "of the nose is at most 0.95, or that of every one of the four hand keypoints is at most 0.8. That "
            "code takes 13 pixels for 0.7 mm."
        ),
        data=pynwb.H5DataIO(distance, compression="gzip"),
        unit="pixels",
        **clock,
    )

    tables = []
    if window:
        tables.append(handling_table(window))
        span = (float(window["start_s"]), float(window["end_s"]))
        sniffs = foodsniff.kinematics.detect_sniffs(
            pose=session.pose, confidence=session.confidence, times=times, window=span
        )
        if len(sniffs):
            estimates = instants(
                name=ESTIMATES.rsplit("/", 1)[1],
                description=(
                    "Initial estimates of food sniffs: the times at which the published detection code of the "
                    "paper (Zenodo 10.5281/zenodo.18634310), with the parameters of its example notebook, finds "
                    "the hands brought to the nose in the pose estimation of this file, inside the span of "
                    "intervals/food_handling. They are not the food sniffs the paper analysed, which "
                    "intervals/food_sniffs_published and intervals/food_sniffs_figure_1 hold where the authors "
                    "deposited them, and a later analysis may replace them."
                ),
                times=sniffs.time.tolist(),
                frame=frame,
            )
            estimates.add_column(
                name="amplitude",
                description=(
                    "How far the hand-nose distance dips, in pixels, below its lowest running mean over 2 s "
                    "within the span."
                ),
                data=(sniffs.amplitude_mm / foodsniff.kinematics.MILLIMETRES_PER_PIXEL).tolist(),
            )
            tables.append(estimates)
    tables += deposited(path=path, sources=sources, frame=frame, clock="the pose estimation")
    label = sources["novelty"].get(path)
    if label:
        trials = pynwb.epoch.TimeIntervals(
            name=TRIALS.rsplit("/", 1)[1],
            description=(
                "The recording as one trial, from the first to the last frame of the pose estimation, with what "
                "its session identifier says of the food. The other recordings of the mouse are other files."
            ),
        )
        trials.add_column(name="food", description="The food given, as the session identifier names it.")
        trials.add_column(name="day", description="The day of the experiment, as the session identifier numbers it.")
        trials.add_column(
            name="food_exposure_day",
            description=(
                "Which day of this food this is for the mouse: the rank of the day among the days on which the "
                "mouse's session identifiers name this food."
            ),
        )
        trials.add_column(
            name="novel",
            description=(
                "Whether this is the first day the mouse is given this food (food_exposure_day is 1), when the "
                "paper calls the food novel."
            ),
        )
        trials.add_interval(
            start_time=float(times[0]), stop_time=float(times[-1]), novel=label["food_exposure_day"] == 1, **label
        )
        tables.append(trials)
    return series, tables


def carrier(*, local: pathlib.Path, path: str, sources: dict, target: pathlib.Path) -> list[str]:
    """Write the additions for the file at ``path`` of the Dandiset into a file of their own.

    ``local`` is a copy of that file. Returns where each addition belongs in an NWB file, or nothing for a file
    that gets none, in which case no file is written.
    """
    session = foodsniff.nwb.read_session(local, acquisition=False)
    rate = pose_rate(local) if session.has_pose else None
    series, tables = additions(session=session, rate=rate, path=path, sources=sources)
    if series is None and not tables:
        return []
    file = pynwb.NWBFile(
        session_description="Carrier of the additions",
        identifier="carrier",
        session_start_time=datetime.datetime.now().astimezone(),
    )
    if series is not None:
        file.create_processing_module(name="behavior", description="Carrier").add(series)
    for table in tables:
        file.add_time_intervals(table)
    with pynwb.NWBHDF5IO(str(target), "w") as io:
        io.write(file)
    return [*([DISTANCE] if series is not None else []), *(f"intervals/{table.name}" for table in tables)]


def same(first: h5py.Group, second: h5py.Group, /) -> bool:
    """Whether two groups hold the same datasets and attributes, object IDs aside."""

    def attributes(item: h5py.HLObject) -> dict:
        return {name: numpy.asarray(value).tolist() for name, value in item.attrs.items() if name != "object_id"}

    if set(first) != set(second) or attributes(first) != attributes(second):
        return False
    for name in first:
        one, other = first[name], second[name]
        if attributes(one) != attributes(other) or one.shape != other.shape or one.dtype != other.dtype:
            return False
        values, others = one[()], other[()]
        equal_nan = numpy.asarray(values).dtype.kind == "f"
        if not numpy.array_equal(values, others, equal_nan=equal_nan):
            return False
    return True


def read_sources() -> dict:
    sources = {
        "windows": foodsniff.capsule.handling_windows(),
        "published": events_by_path("published_sniffs.tsv"),
        "figure_1": events_by_path("published_fig1_events.tsv"),
        "novelty": novelty_labels(),
    }
    return sources


def add_behaviour(local: pathlib.Path, /, *, path: str, sources: dict) -> dict:
    """Bring the additions of one file up to date, and return which were written or removed."""
    scratch = local.with_suffix(".additions.nwb")
    wanted = carrier(local=local, path=path, sources=sources, target=scratch)
    if not wanted:
        return {}
    changed = {}
    with h5py.File(scratch, "r") as source, h5py.File(local, "r+") as target:
        for name in ADDITIONS:
            if name not in wanted:
                if name in target:
                    del target[name]
                    changed[name] = "removed"
                continue
            if name in target and same(source[name], target[name]):
                continue
            if name in target:
                del target[name]
            parent, child = name.rsplit("/", 1)
            source[parent].copy(child, target.require_group(parent), child)
            changed[name] = "written"
    scratch.unlink()
    return changed


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("paths", nargs="*", help="Paths of NWB files in the Dandiset; every NWB file when none")
    parser.add_argument("--work", type=pathlib.Path, required=True, help="A directory for the files in passing")
    arguments = parser.parse_args()
    sources = read_sources()

    def edit(local: pathlib.Path, /, *, path: str) -> dict:
        return add_behaviour(local, path=path, sources=sources)

    in_place.edit_assets(arguments.paths, work=arguments.work, edit=edit, label="additions")


if __name__ == "__main__":
    main()
