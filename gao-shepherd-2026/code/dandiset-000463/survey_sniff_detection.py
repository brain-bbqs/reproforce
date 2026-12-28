"""
Measure what the published detection of food sniffs finds in the NWB files of EMBER Dandiset 000463.

This backs two statements of ``../../dandiset-000463/README.md``. For every file that ``assets.tsv`` pins with pose
estimation, the script runs ``foodsniff.kinematics.detect_sniffs`` over the whole span of trusted tracking, and in
the files the authors set a food-handling window for, inside that window too. It reports:

- how many of the food sniffs found inside the windows are also found when the detection is run over the whole
  span, which is why the files without a window are given no estimates;
- how many of the authors' own events, from their per-video event files and from their table for Fig. 1, the
  estimates inside the windows match, an estimate matching an event that is at most ``TOLERANCE`` seconds from it.

Run from the repository root:

    PYTHONPATH=gao-shepherd-2026/code python gao-shepherd-2026/code/dandiset-000463/survey_sniff_detection.py
"""

import pathlib

import add_behaviour
import numpy

import foodsniff.dandiset
import foodsniff.kinematics
import foodsniff.nwb

TABLES = pathlib.Path(__file__).resolve().parents[2] / "dandiset-000463"
TOLERANCE = 0.0101


def matched(events: numpy.ndarray, others: numpy.ndarray, /) -> int:
    """How many of ``events`` have one of ``others`` within the tolerance."""
    if len(events) == 0 or len(others) == 0:
        return 0
    count = int(sum(numpy.abs(others - event).min() <= TOLERANCE for event in events))
    return count


def main() -> None:
    files = foodsniff.dandiset.fetch(TABLES / "assets.tsv")
    sources = add_behaviour.read_sources()
    posed = windowed = 0
    inside = also_whole = seconds = 0
    tally = {name: {"files": 0, "events": 0, "matched": 0, "estimates": 0} for name in ("published", "figure_1")}
    for path, local in sorted(files.items()):
        session = foodsniff.nwb.read_session(local, acquisition=False)
        if not session.has_pose:
            continue
        posed += 1
        window = sources["windows"].get(path)
        if not window:
            continue
        windowed += 1
        tracking = {"pose": session.pose, "confidence": session.confidence, "times": session.pose_times}
        span = (float(window["start_s"]), float(window["end_s"]))
        estimates = foodsniff.kinematics.detect_sniffs(**tracking, window=span).time
        whole = foodsniff.kinematics.tracked_window(confidence=session.confidence, times=session.pose_times)
        everywhere = foodsniff.kinematics.detect_sniffs(**tracking, window=whole).time
        inside += len(estimates)
        seconds += span[1] - span[0]
        also_whole += matched(estimates, everywhere)
        for name, counts in tally.items():
            events = numpy.array([float(row["sniff_time_s"]) for row in sources[name].get(path, [])])
            if len(events):
                counts["files"] += 1
                counts["events"] += len(events)
                counts["matched"] += matched(events, estimates)
                counts["estimates"] += len(estimates)
    print(f"{posed} files with pose estimation, {windowed} with a food-handling window of {seconds:.0f} s in all")
    print(f"food sniffs found inside the windows: {inside}")
    print(f"of those, also found when the detection runs over the whole tracked span: {also_whole}")
    for name, counts in tally.items():
        print(
            f"{name}: {counts['matched']} of the authors' {counts['events']} events in {counts['files']} files "
            f"are matched by one of the {counts['estimates']} estimates of those files"
        )


if __name__ == "__main__":
    main()
