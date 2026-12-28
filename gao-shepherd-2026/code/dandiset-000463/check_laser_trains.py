"""
Summarise the trains of laser pulses that the NWB files of EMBER Dandiset 000463 tabulate.

``add_stimulation_events.py`` cuts the laser's pulses into trains where they pause. For every file that
``assets.tsv`` pins with the two tables, this script reads them back and reports the pulses per train, the pulse
frequency and width, how evenly the pulses of a train are spaced, and the trains whose pulse count is not the usual
one of their file. A train cut in the wrong place would show as uneven spacing. Run from the repository root:

    PYTHONPATH=gao-shepherd-2026/code python gao-shepherd-2026/code/dandiset-000463/check_laser_trains.py
"""

import collections
import pathlib

import h5py
import numpy

import foodsniff.dandiset

TABLES = pathlib.Path(__file__).resolve().parents[2] / "dandiset-000463"
TRAINS, PULSES = "intervals/optogenetic_stimulation", "intervals/optogenetic_pulses"


def main() -> None:
    files = foodsniff.dandiset.fetch(TABLES / "assets.tsv")
    counts, frequencies, widths = collections.Counter(), collections.Counter(), collections.Counter()
    spread, unusual = [], []
    tabulated = trains_total = pulses_total = 0
    for path, local in sorted(files.items()):
        with h5py.File(local, "r") as file:
            if TRAINS not in file:
                continue
            trains = {name: file[TRAINS][name][()] for name in ("start_time", "number_of_pulses", "pulse_frequency")}
            pulses = {name: file[PULSES][name][()] for name in ("start_time", "stop_time", "train")}
        tabulated += 1
        trains_total += len(trains["start_time"])
        pulses_total += len(pulses["start_time"])
        counts.update(trains["number_of_pulses"].tolist())
        frequencies.update(numpy.round(trains["pulse_frequency"]).astype(int).tolist())
        widths.update(numpy.round((pulses["stop_time"] - pulses["start_time"]) * 1e3, 1).tolist())
        usual = collections.Counter(trains["number_of_pulses"].tolist()).most_common(1)[0][0]
        for index, count in enumerate(trains["number_of_pulses"]):
            intervals = numpy.diff(pulses["start_time"][pulses["train"] == index])
            if len(intervals):
                spread.append(float(intervals.max() / intervals.min()))
            if count != usual:
                unusual.append(f"{path}: train {index} at {trains['start_time'][index]:.3f} s has {count} pulses")
    print(f"{tabulated} files, {trains_total} trains, {pulses_total} pulses")
    print("pulses per train:", dict(sorted(counts.items())))
    print("pulse frequency of a train, Hz:", dict(sorted(frequencies.items())))
    print("pulse width, ms:", dict(sorted(widths.items())))
    print(f"longest over shortest interval between the pulses of a train: at most {max(spread):.4f}")
    print("trains with another pulse count than is usual in their file:")
    print("\n".join(unusual))


if __name__ == "__main__":
    main()
