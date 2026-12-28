"""
Add the laser pulses of a session, as tables of events, to NWB files of EMBER Dandiset 000463.

The files record optogenetic photostimulation only as the TTL trigger of the laser, the second channel of
``acquisition/DigitalInput``. This script reads that channel and adds two ``TimeIntervals`` tables to every file
that has pulses:

- ``intervals/optogenetic_stimulation`` has one row per train of pulses, from the start of its first pulse to
  the end of its last, with the number of pulses, their frequency and their width. A train ends at a pause: an
  interval between the starts of two pulses that is longer than 0.5 s, or longer than one and a half times the
  shorter of the intervals before and after it. Judging a pause by its neighbours keeps a train at 20 Hz whole
  in a session that also has trains at 50 Hz;
- ``intervals/optogenetic_pulses`` has one row per pulse, from a rise of the trigger to its next fall, with the
  row of the train it belongs to.

The times are on the clock of the acquisition channels, which the pose estimation and the video frames share, so
any series of the file can be aligned to either table. Neurosift offers that on a ``TimeIntervals`` table as
"Event Related Signal".

The tables say when the laser was triggered and nothing else. Where the light went, its wavelength and its power
are not in the files (see ``README.md``).

Nothing else in a file changes. A file without laser pulses, or one whose tables are those this script would
write, is left alone, so the script can be run again; tables that differ are written anew. It needs the ``dandi``
and ``pynwb`` packages and an owner's API key in
``EMBER_DANDI_API_KEY``. Run from the repository root, for every NWB file or for those named:

    python gao-shepherd-2026/code/dandiset-000463/add_stimulation_events.py --work /scratch/nwb
    python gao-shepherd-2026/code/dandiset-000463/add_stimulation_events.py --work /scratch/nwb sub-X/sub-X_ses-Y_image.nwb
"""

import argparse
import datetime
import pathlib

import h5py
import in_place
import numpy
import pynwb
import pynwb.epoch

DIGITAL = "acquisition/DigitalInput"
LASER_CHANNEL = 1
TRAINS = "optogenetic_stimulation"
PULSES = "optogenetic_pulses"
TRAIN_BREAK = 1.5
LONGEST_INTERVAL = 0.5
SOURCE = (
    "read from the second channel of acquisition/DigitalInput, the TTL trigger of the laser, and on the clock of "
    "that series"
)


def laser_pulses(digital: h5py.Group, /) -> tuple[numpy.ndarray, numpy.ndarray]:
    """The start and the stop of every laser pulse, in seconds on the clock of the digital series."""
    data = digital["data"][()]
    data = data.T if data.ndim == 2 and data.shape[0] < data.shape[1] else data
    if data.ndim != 2 or data.shape[1] <= LASER_CHANNEL:
        return numpy.empty(0), numpy.empty(0)
    laser = data[:, LASER_CHANNEL].astype(numpy.int8)
    steps = numpy.diff(laser)
    rises, falls = numpy.flatnonzero(steps == 1) + 1, numpy.flatnonzero(steps == -1) + 1
    if laser[0] or laser[-1] or len(rises) != len(falls):
        raise ValueError("The recording starts or ends within a laser pulse")
    start = float(digital["starting_time"][()])
    rate = float(digital["starting_time"].attrs["rate"])
    return start + rises / rate, start + falls / rate


def train_of_each_pulse(starts: numpy.ndarray, /) -> numpy.ndarray:
    """The index of the train each pulse belongs to, a train ending where the pulses pause.

    An interval between two pulses is a pause if it is longer than ``LONGEST_INTERVAL``, or longer than
    ``TRAIN_BREAK`` times the shorter of the intervals on either side of it.
    """
    intervals = numpy.diff(starts)
    before = numpy.concatenate([[numpy.inf], intervals[:-1]])
    after = numpy.concatenate([intervals[1:], [numpy.inf]])
    pauses = (intervals > LONGEST_INTERVAL) | (intervals > TRAIN_BREAK * numpy.minimum(before, after))
    return numpy.concatenate([[0], numpy.cumsum(pauses)]).astype(int)


def tables(*, starts: numpy.ndarray, stops: numpy.ndarray) -> list[pynwb.epoch.TimeIntervals]:
    """The table of trains and the table of pulses."""
    train = train_of_each_pulse(starts)
    trains = pynwb.epoch.TimeIntervals(
        name=TRAINS,
        description=(
            "Trains of laser pulses (optogenetic photostimulation), one row per train, from the start of its first "
            f"pulse to the end of its last. Pulses are {SOURCE}. A train ends at a pause: an interval between the "
            f"starts of two pulses that is longer than {LONGEST_INTERVAL} s, or longer than {TRAIN_BREAK} times the "
            "shorter of the intervals before and after it."
        ),
    )
    trains.add_column(name="number_of_pulses", description="The number of laser pulses in the train.")
    trains.add_column(
        name="pulse_frequency",
        description="The pulses per second within the train, from the first pulse's start to the last's, in Hz.",
    )
    trains.add_column(name="pulse_width", description="The median duration of the train's pulses, in seconds.")
    for index in range(int(train[-1]) + 1):
        members = numpy.flatnonzero(train == index)
        first, last = members[0], members[-1]
        span = float(starts[last] - starts[first])
        trains.add_interval(
            start_time=float(starts[first]),
            stop_time=float(stops[last]),
            number_of_pulses=len(members),
            pulse_frequency=(len(members) - 1) / span if span > 0 else float("nan"),
            pulse_width=float(numpy.median(stops[members] - starts[members])),
        )
    pulses = pynwb.epoch.TimeIntervals(
        name=PULSES,
        description=(
            "Laser pulses (optogenetic photostimulation), one row per pulse, from a rise of the laser's trigger to "
            f"its next fall. Pulses are {SOURCE}."
        ),
    )
    pulses.add_column(name="train", description=f"The row of intervals/{TRAINS} that holds the pulse's train.")
    for start, stop, index in zip(starts, stops, train):
        pulses.add_interval(start_time=float(start), stop_time=float(stop), train=int(index))
    return [trains, pulses]


def content(table: h5py.Group | pynwb.epoch.TimeIntervals, /) -> dict:
    """What a table says: its description and its columns, whether it is in a file or yet to be written."""
    if isinstance(table, h5py.Group):
        columns = {name: table[name][()].tolist() for name in table.attrs["colnames"]}
        return {"description": str(table.attrs["description"]), **columns}
    return {"description": table.description, **{name: list(table[name].data) for name in table.colnames}}


def add_events(local: pathlib.Path, /, *, path: str = "") -> dict:
    """Write the two tables into a file that has laser pulses and not these tables, and return what was written."""
    with h5py.File(local, "r") as file:
        starts, stops = laser_pulses(file[DIGITAL]) if DIGITAL in file else (numpy.empty(0), numpy.empty(0))
        if len(starts) == 0:
            return {}
        built = tables(starts=starts, stops=stops)
        current = all(
            f"intervals/{table.name}" in file and content(file[f"intervals/{table.name}"]) == content(table)
            for table in built
        )
    if current:
        return {}
    scratch = local.with_suffix(".events.nwb")
    carrier = pynwb.NWBFile(
        session_description="Carrier of the tables",
        identifier="carrier",
        session_start_time=datetime.datetime.now().astimezone(),
    )
    for table in built:
        carrier.add_time_intervals(table)
    with pynwb.NWBHDF5IO(str(scratch), "w") as io:
        io.write(carrier)
    with h5py.File(scratch, "r") as source, h5py.File(local, "r+") as target:
        intervals = target.require_group("intervals")
        for table in built:
            if table.name in intervals:
                del intervals[table.name]
            source["intervals"].copy(table.name, intervals, table.name)
    scratch.unlink()
    return {"trains": len(built[0]), "pulses": len(built[1])}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("paths", nargs="*", help="Paths of NWB files in the Dandiset; every NWB file when none")
    parser.add_argument("--work", type=pathlib.Path, required=True, help="A directory for the files in passing")
    arguments = parser.parse_args()
    in_place.edit_assets(arguments.paths, work=arguments.work, edit=add_events, label="events")


if __name__ == "__main__":
    main()
