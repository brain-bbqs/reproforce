"""What every capsule's ``code/claim.py`` does before and after its own analysis."""

import argparse
import csv
import dataclasses
import pathlib

import numpy

from . import analyses, breathing, dandiset, kinematics, nwb, sessions

ANNOTATIONS = pathlib.Path(__file__).resolve().parent.parent.parent / "annotations"
PELLET = "P"


@dataclasses.dataclass
class Recording:
    """One session with the events the capsules analyse, inside its food-handling window."""

    row: dict
    session: nwb.Session
    cohort: str
    day: int | None
    food: str
    window: tuple[float, float] | None = None
    food_window: tuple[float, float] | None = None
    annotated: bool = False
    sniffs: kinematics.Sniffs | None = None
    breaths: breathing.Breaths | None = None

    @property
    def subject(self) -> str:
        return self.session.subject

    @property
    def name(self) -> str:
        return pathlib.PurePosixPath(self.row["path"]).name.removesuffix(".nwb")

    @property
    def handling_seconds(self) -> float:
        return self.window[1] - self.window[0] if self.window else 0.0

    def food_in_hand(self, times: numpy.ndarray, /) -> numpy.ndarray:
        """Whether each time falls in the span of the breaths the authors labelled with this session's food."""
        held = (times >= self.food_window[0] - 1e-6) & (times <= self.food_window[1] + 1e-6)
        return held


def arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=pathlib.Path, required=True, help="The capsule's pinned asset manifest")
    parser.add_argument("--out", type=pathlib.Path, required=True, help="The capsule's derivatives directory")
    parsed = parser.parse_args()
    parsed.out.mkdir(parents=True, exist_ok=True)
    return parsed


def read_table(path: pathlib.Path, /) -> list[dict]:
    with path.open(newline="") as file:
        rows = list(csv.DictReader(file, delimiter="\t"))
    return rows


def handling_windows() -> dict[str, dict]:
    """The authors' food-handling window of each session, by Dandiset path (see ``code/extract_annotations.py``)."""
    windows = {row["path"]: row for row in read_table(ANNOTATIONS / "handling_windows.tsv")}
    return windows


def load(
    manifest: pathlib.Path, /, *, sniffs: bool = True, breaths: bool = True, annotated_only: bool = True
) -> list[Recording]:
    """Every session of the manifest, fetched and verified, with its food sniffs and breaths where it has them.

    Events are detected inside the food-handling window the authors set for the session. A session they set none
    for is left out, or with ``annotated_only`` false is given the span of its trusted tracking instead.
    """
    files = dandiset.fetch(manifest)
    windows = handling_windows()
    recordings = []
    for row in dandiset.read_manifest(manifest):
        session = nwb.read_session(files[row["path"]])
        described = sessions.describe(subject=session.subject, identifier=session.identifier)
        recording = Recording(
            row=row, session=session, cohort=described["cohort"], day=described["day"], food=described["food"]
        )
        annotation = windows.get(row["path"])
        if annotation:
            recording.window = (float(annotation["start_s"]), float(annotation["end_s"]))
            recording.food_window = (float(annotation["food_start_s"]), float(annotation["food_end_s"]))
            recording.annotated = True
            if annotation["food"] != "n/a":
                recording.food = annotation["food"]
        elif annotated_only:
            continue
        elif session.has_pose:
            recording.window = kinematics.tracked_window(confidence=session.confidence, times=session.pose_times)
        if sniffs and session.has_pose and recording.window:
            recording.sniffs = kinematics.detect_sniffs(
                pose=session.pose, confidence=session.confidence, times=session.pose_times, window=recording.window
            )
        if breaths and session.has_thermistor:
            recording.breaths = breathing.detect_breaths(
                session.thermistor, rate=session.analog_rate, window=recording.window
            )
        recordings.append(recording)
    return recordings


def write_table(rows: list[dict], /, *, path: pathlib.Path) -> None:
    """A tab-separated table with the columns of its first row, numbers written with ten significant digits."""
    if not rows:
        path.write_text("")
        return
    with path.open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]), delimiter="\t", lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow(
                {
                    key: (f"{value:.10g}" if isinstance(value, (float, numpy.floating)) else value)
                    for key, value in row.items()
                }
            )


def latency_table(recordings: list[Recording], /, *, food: str = PELLET) -> list[dict]:
    """One row per food sniff with ``food`` in hand: its latency to the closest inspiration start.

    As in the authors' table of Fig. 1, a food sniff counts when the inspiration closest to it carries the food's
    label, and an inspiration closest to two food sniffs counts once, with the later one.
    """
    rows = []
    for recording in recordings:
        if recording.sniffs is None or recording.breaths is None or recording.food != food:
            continue
        starts = recording.breaths.inspiration_start
        if len(recording.sniffs) == 0 or len(starts) < 2:
            continue
        closest = analyses.nearest(recording.sniffs.time, to=starts)
        last = {int(breath): index for index, breath in enumerate(closest)}
        for breath, index in sorted(last.items()):
            if not recording.food_in_hand(starts[breath : breath + 1])[0]:
                continue
            rows.append(
                {
                    "subject": recording.subject,
                    "session": recording.name,
                    "path": recording.row["path"],
                    "sniff_time_s": recording.sniffs.time[index],
                    "sniff_frame": int(recording.sniffs.frame[index]),
                    "inspiration_start_s": starts[breath],
                    "latency_ms": (recording.sniffs.time[index] - starts[breath]) * 1000,
                    "amplitude_mm": recording.sniffs.amplitude_mm[index],
                }
            )
    return rows


def published_fig1_events() -> list[dict]:
    """The authors' own table of the food sniffs of Fig. 1 (see ``code/extract_annotations.py``)."""
    rows = read_table(ANNOTATIONS / "published_fig1_events.tsv")
    return rows


def head_hand_table(recordings: list[Recording], /, *, food: str = PELLET) -> list[dict]:
    """One row per food sniff of ``latency_table`` with the movements of the head and the hands along the midline."""
    by_path = {recording.row["path"]: recording for recording in recordings}
    rows = []
    for event in latency_table(recordings, food=food):
        recording = by_path[event["path"]]
        rate = kinematics.frame_rate(recording.session.pose_times)
        parts = analyses.head_and_hand(pose=recording.session.pose, frame=event["sniff_frame"], rate=rate)
        if parts is not None:
            rows.append({"subject": recording.subject, "session": recording.name, **parts})
    return rows


def food_sniff_breaths(recording: Recording, /) -> numpy.ndarray:
    """For each breath of a session, whether it is the breath closest to a food sniff, as the authors flag it."""
    flags = numpy.zeros(len(recording.breaths), dtype=bool)
    if recording.sniffs is not None and len(recording.sniffs) and len(recording.breaths) > 1:
        flags[analyses.nearest(recording.sniffs.time, to=recording.breaths.inspiration_start)] = True
    return flags


def laser_rate_table(recordings: list[Recording], /) -> list[dict]:
    """One row per mouse: its mean food sniff rate over photostimulation trains, during them and around them."""
    trains: dict[str, list] = {}
    cohorts = {}
    for recording in recordings:
        session = recording.session
        if recording.sniffs is None or session.laser is None:
            continue
        kept = analyses.curated_trains(
            analyses.laser_trains(session.laser, rate=session.digital_rate), window=recording.window
        )
        rates = analyses.train_rates(sniff_times=recording.sniffs.time, trains=kept)
        trains.setdefault(recording.subject, []).extend(rates)
        cohorts[recording.subject] = recording.cohort
    rows = []
    for subject, rates in trains.items():
        if not rates:
            continue
        rows.append(
            {
                "subject": subject,
                "cohort": cohorts[subject],
                "trains": len(rates),
                "off_rate_per_min": float(numpy.mean([rate["off"] for rate in rates])),
                "on_rate_per_min": float(numpy.mean([rate["on"] for rate in rates])),
            }
        )
    return rows
