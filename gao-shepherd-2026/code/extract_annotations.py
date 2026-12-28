"""
Extract, from the authors' Zenodo deposit, the annotations the Dandiset lacks, keyed by Dandiset asset path.

The deposit (10.5281/zenodo.18634310, Gao and Barrett, CC-BY-4.0) holds, for each video the authors analysed, the
food-handling window they set by hand, and their tables of events. None of this is in EMBER Dandiset 000463. This
script reads ``source_data.zip`` of the deposit, matches each video to an NWB file of the Dandiset through the
identifiers that ``../dandiset-000463/audit.tsv`` lists, and writes, beside itself:

- ``handling_windows.tsv``: the food-handling window of each video and, where the deposit labels breaths by the
  food in hand, that food with the first and last inspiration start that carry its label;
- ``laser_trains.tsv``: the photostimulation trains the authors kept for each video;
- ``published_fig1_events.tsv``: the 344 food sniffs of Fig. 1, each with its inspiration start;
- ``published_sniffs.tsv``: every food sniff time in the deposit's per-video event files;
- ``behaviour_epochs.tsv``: the behaviours scored by eye for Fig. 4, such as foraging and rearing.

Times are seconds on the clock of the NWB file's acquisition channels. Run from the repository root:

    PYTHONPATH=gao-shepherd-2026/code python gao-shepherd-2026/code/extract_annotations.py
"""

import csv
import pathlib
import re

import numpy

import foodsniff.capsule
import foodsniff.zenodo

PROJECT = pathlib.Path(__file__).resolve().parent.parent
HERE = PROJECT / "annotations"
AUDIT = PROJECT / "dandiset-000463" / "audit.tsv"
STAMP = re.compile(r"-(\d{10,14})")
# The stamp of a video name, which some of the deposit's file names join to the day without a hyphen.
VIDEO_STAMP = re.compile(r"(\d{14})$|-(\d{10,14})")


def sessions() -> list[dict]:
    with AUDIT.open(newline="") as file:
        rows = list(csv.DictReader(file, delimiter="\t"))
    return rows


def find(*, subject: str, stamp: str, rows: list[dict]) -> dict | None:
    """The Dandiset session of a subject whose identifier holds the video's time stamp, or a prefix of it.

    Some identifiers in the Dandiset lost the last digits of the time stamp, so the longest one that the video's
    stamp starts with is taken.
    """
    best = None
    for row in rows:
        if row["subject"].lower() != subject.lower():
            continue
        found = STAMP.search(row["identifier"])
        if found and stamp.startswith(found.group(1)) and (best is None or len(found.group(1)) > len(best[0])):
            best = (found.group(1), row)
    return best[1] if best else None


def main() -> None:
    rows = sessions()
    archive = foodsniff.zenodo.fetch_archive()
    windows: dict[str, dict] = {}
    trains, sniffs, epochs, unmatched = [], [], [], []

    breaths = foodsniff.zenodo.load(archive, member="source_data/INSP_df_all2.pkl")
    for (mouse, day, video), table in breaths.groupby(["mouse_id", "day_id", "vid_id"], sort=True):
        session = find(subject=mouse, stamp=video, rows=rows)
        if session is None:
            unmatched.append(f"{mouse}{day}-{video}")
            continue
        # The table labels each breath with the food in hand: N before the food is held, then P, S or F.
        start = float(table.tracking_times_start.iloc[0])
        foods = sorted(set(table.foodtype) - {"N"})
        food = foods[0] if foods else "N"
        held = table[table.foodtype == food]
        windows[session["path"]] = {
            "path": session["path"],
            "subject": session["subject"],
            "video": f"{mouse}{day}-{video}",
            "start_s": start,
            "end_s": float(table.tracking_times_end.iloc[0]),
            "food": food,
            "food_start_s": start + float(held.t0.min()),
            "food_end_s": start + float(held.t0.max()),
            "zenodo_file": "INSP_df_all2.pkl",
        }

    for member in sorted(name for name in archive.namelist() if "_event_t" in name and name.endswith(".pkl")):
        video = pathlib.PurePosixPath(member).name.split("_event_t")[0]
        subject = re.match(r"(?:c15_?)?([A-Za-z]+\d+)", video).group(1)
        stamp = VIDEO_STAMP.search(video)
        session = find(subject=subject, stamp=stamp.group(1) or stamp.group(2), rows=rows)
        if session is None:
            unmatched.append(video)
            continue
        events = foodsniff.zenodo.load(archive, member=member)
        place = {"path": session["path"], "subject": session["subject"]}
        if "/fig4_events/" in member:
            # The behaviours scored by eye for Fig. 4, each a flat list of starts and ends.
            for label, times in events.items():
                if label in ("sniffs", "fH_times") or len(times) < 2:
                    continue
                for start, end in zip(times[0::2], times[1::2]):
                    epochs.append({**place, "behaviour": label, "start_s": float(start), "end_s": float(end)})
            continue
        windows.setdefault(
            session["path"],
            {
                **place,
                "video": video,
                "start_s": float(events["fH_times"][0]),
                "end_s": float(events["fH_times"][1]),
                "food": "n/a",
                "food_start_s": float(events["fH_times"][0]),
                "food_end_s": float(events["fH_times"][1]),
                "zenodo_file": pathlib.PurePosixPath(member).name,
            },
        )
        starts = numpy.atleast_1d(events.get("laser_train_starts", []))
        ends = numpy.atleast_1d(events.get("laser_train_ends", []))
        for start, end in zip(starts, ends):
            trains.append({**place, "start_s": float(start), "end_s": float(end)})
        times, _, amplitudes = (numpy.atleast_1d(part) for part in events["sniffs"])
        for time, amplitude in zip(times, amplitudes):
            sniffs.append({**place, "sniff_time_s": float(time), "amplitude_px": float(amplitude)})

    published = foodsniff.zenodo.load(archive, member="source_data/sniff_df_P_6mice.pkl")
    figure = []
    for _, event in published.iterrows():
        session = find(subject=event.mouse_id, stamp=event.vid_id, rows=rows)
        figure.append(
            {
                "path": session["path"] if session else "n/a",
                "subject": event.mouse_id,
                "video": f"{event.mouse_id}{event.day_id}-{event.vid_id}",
                "inspiration_start_s": float(event.t0 + event.tracking_times_start),
                "sniff_time_s": float(event.hand_sniff + event.tracking_times_start),
            }
        )

    foodsniff.capsule.write_table(
        sorted(windows.values(), key=lambda row: row["path"]), path=HERE / "handling_windows.tsv"
    )
    foodsniff.capsule.write_table(
        sorted(trains, key=lambda row: (row["path"], row["start_s"])), path=HERE / "laser_trains.tsv"
    )
    foodsniff.capsule.write_table(
        sorted(sniffs, key=lambda row: (row["path"], row["sniff_time_s"])), path=HERE / "published_sniffs.tsv"
    )
    foodsniff.capsule.write_table(figure, path=HERE / "published_fig1_events.tsv")
    foodsniff.capsule.write_table(
        sorted(epochs, key=lambda row: (row["path"], row["start_s"])), path=HERE / "behaviour_epochs.tsv"
    )
    print(f"{len(windows)} windows, {len(trains)} laser trains, {len(sniffs)} sniffs, {len(figure)} Fig. 1 events")
    print(f"unmatched videos: {unmatched}")


if __name__ == "__main__":
    main()
