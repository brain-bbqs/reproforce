"""
Write a corrected copy of the NWB file of EMBER Dandiset 000479, and change nothing else.

    PYTHONPATH=seeber-suthana-2024/code python seeber-suthana-2024/dandiset-000479/repackage.py \\
        original.nwb corrected.nwb

Copies the file and edits the copy in place with h5py, so that every object keeps its ID and every array its bytes
apart from the corrections listed in ``README.md`` under "Corrections that need no decision from the authors". The
arrays the conversion left out are read from the authors' deposit (Zenodo 10.5281/zenodo.13743052), which is
downloaded into the cache and checked against its MD5. ``compare.py`` then lists what differs between the two files.

Nothing here touches the archive.
"""

import argparse
import datetime
import pathlib
import shutil
import uuid

import h5py
import numpy

import navigation.deposit

RATE = 250.0
TEXT = h5py.string_dtype()
SESSION_DESCRIPTION = (
    "Data behind the figures of Seeber et al. (2025), Human neural dynamics of real-world and imagined navigation: "
    "group means, example recordings and model outputs of five participants. Not a recording session."
)
DESCRIPTIONS = {
    "processing/analysis/reconstructed_route_rep": (
        "Reconstructed route representations of real-world navigation, imagined navigation and the control "
        "condition, and the route structure (baseline_model), with every route segment brought to one length "
        "(scratch/n_seg samples). One value per sample at 250 Hz. Fig. 4d,e."
    ),
    "processing/analysis/reconstructed_route_rep/condition": "Condition label (real, imagined, control, baseline_model)",
    "processing/analysis/reconstructed_route_rep/route_reconstruction": (
        "Reconstructed route representation, one value per sample at 250 Hz (z). Fig. 4d shows means over 0.5 s."
    ),
    "processing/analysis/route_models": (
        "-sine and cosine route models (baseline_model) for the left and right routes, and their reconstruction "
        "from theta dynamics in real-world navigation, imagined navigation and the control condition. One value "
        "per sample at 250 Hz, on the time base of the average walks."
    ),
    "processing/analysis/route_models/condition": "Condition label (baseline_model, real, imagined, control)",
    "processing/analysis/route_models/theta_reconstruction": "Theta reconstructions during the walking routes (z)",
    "processing/analysis/corr_theta": (
        "Temporal consistency: the correlation between the mean theta signals of two random halves of the trials, "
        "averaged over 1,000 splits, for the control, imagined and real-world conditions. Fig. 3d,e."
    ),
    "processing/analysis/route_probability_maps": (
        "2D histograms of actual against estimated relative position within a route segment, normalised to the "
        "value of a uniform distribution. Rows are the actual position and columns the estimated position, on the "
        "axis lin_ax in percent of a segment. Fig. 4g."
    ),
    "processing/ecephys/avg_theta_turns_sem": (
        "Standard error of the mean theta activity aligned with all turns across participants"
    ),
}
TURN_ALIGNED = (
    "processing/behavior/hip_speed/hip_speed_turns",
    "processing/behavior/hip_angular_velocity/hip_angular_velocity_turns",
)
GENERAL = {
    "institution": "University of California, Los Angeles",
    "lab": "Suthana Lab",
}
KEYWORDS = ["memory", "navigation", "imagination", "iEEG", "hippocampus"]
PUBLICATIONS = ["doi:10.1038/s41562-025-02119-3"]


def identifier() -> str:
    return str(uuid.uuid4())


def replace(group: h5py.Group, name: str, /, *, data, **options) -> h5py.Dataset:
    """A dataset with new content and the attributes, object ID included, of the one it replaces."""
    attributes = dict(group[name].attrs)
    del group[name]
    dataset = group.create_dataset(name, data=data, **options)
    for key, value in attributes.items():
        dataset.attrs[key] = value
    return dataset


def column(
    table: h5py.Group, name: str, /, *, data, description: str, kind: str = "VectorData", **options
) -> h5py.Dataset:
    dataset = table.create_dataset(name, data=data, **options)
    dataset.attrs["namespace"] = "hdmf-common"
    dataset.attrs["neurodata_type"] = kind
    dataset.attrs["object_id"] = identifier()
    if kind == "VectorData":
        dataset.attrs["description"] = description
    return dataset


def new_table(parent: h5py.Group, name: str, /, *, description: str, columns: dict[str, tuple]) -> None:
    """A DynamicTable of plain columns: ``columns`` maps a name to its values and its description."""
    table = parent.create_group(name)
    table.attrs["namespace"] = "hdmf-common"
    table.attrs["neurodata_type"] = "DynamicTable"
    table.attrs["object_id"] = identifier()
    table.attrs["description"] = description
    table.attrs["colnames"] = numpy.array(list(columns), dtype=TEXT)
    rows = len(next(iter(columns.values()))[0])
    column(table, "id", data=numpy.arange(rows), description="", kind="ElementIdentifiers")
    for key, (values, text) in columns.items():
        options = {"dtype": TEXT} if isinstance(values[0], str) else {}
        column(table, key, data=values, description=text, **options)


def add_control_reconstruction(file: h5py.File, deposit: dict, /) -> None:
    """The control condition's reconstruction along the routes, which the conversion left out, as four more rows."""
    table = file["processing/analysis/route_models"]
    data = table["theta_reconstruction"][()]
    ends = list(table["theta_reconstruction_index"][()])
    labels = {key: [value.decode() for value in table[key][()]] for key in ("condition", "model_type", "direction")}
    for direction, variable in (("left", "Ctrl_recon_L"), ("right", "Ctrl_recon_R")):
        values = deposit["data_4.mat"][variable]
        for model_type, index in (("-sine", 1), ("cosine", 0)):
            data = numpy.concatenate([data, values[:, index]])
            ends.append(len(data))
            labels["condition"].append("control")
            labels["model_type"].append(model_type)
            labels["direction"].append(direction)
    replace(table, "theta_reconstruction", data=data, compression="gzip", compression_opts=4)
    index = replace(table, "theta_reconstruction_index", data=numpy.array(ends, dtype=numpy.uint32))
    index.attrs["target"] = table["theta_reconstruction"].ref
    replace(table, "id", data=numpy.arange(len(ends)))
    for key, values in labels.items():
        replace(table, key, data=values, dtype=TEXT)


def add_turns_and_segments(file: h5py.File, deposit: dict, /) -> None:
    """The times of the turns of the example participant and of the segment bounds, which the conversion left out."""
    task = file["processing/task"]
    turns = {
        "left": deposit["data_2.mat"]["P4_turn_left"].ravel().astype(float),
        "right": deposit["data_2.mat"]["P4_turn_right"].ravel().astype(float),
    }
    new_table(
        task,
        "example_turns",
        description=(
            "Times of the four turns of each route in the example time-frequency plots of participant S4 "
            "(processing/ecephys/wavelet_power_left_walks and wavelet_power_right_walks; the vertical lines of "
            "Fig. 2b). From P4_turn_left and P4_turn_right of the authors' deposit, as (sample - 1) / 250 Hz."
        ),
        columns={
            "direction": ([d for d in turns for _ in turns[d]], "Route (left, right)"),
            "turn": (
                numpy.array([n + 1 for d in turns for n in range(len(turns[d]))]),
                "Number of the turn along the route",
            ),
            "turn_time": (
                numpy.concatenate([(turns[d] - 1) / RATE for d in turns]),
                "Time of the turn from the start of the walk, in seconds",
            ),
        },
    )
    bounds = {
        "left": deposit["data_4.mat"]["seg_left"].ravel().astype(float),
        "right": deposit["data_4.mat"]["seg_right"].ravel().astype(float),
    }
    new_table(
        task,
        "route_segments",
        description=(
            "The five linear segments of each route on the time base of the group average walks "
            "(processing/behavior/average_walks, 250 Hz). From seg_left and seg_right of the authors' deposit: "
            "segment n spans samples seg(n) + 1 to seg(n + 1), given here as seg / 250 Hz."
        ),
        columns={
            "direction": ([d for d in bounds for _ in bounds[d][:-1]], "Route (left, right)"),
            "segment": (
                numpy.array([n + 1 for d in bounds for n in range(len(bounds[d]) - 1)]),
                "Number of the segment along the route",
            ),
            "start_time": (
                numpy.concatenate([bounds[d][:-1] / RATE for d in bounds]),
                "Start of the segment from the start of the walk, in seconds",
            ),
            "stop_time": (
                numpy.concatenate([bounds[d][1:] / RATE for d in bounds]),
                "End of the segment from the start of the walk, in seconds",
            ),
        },
    )


def correct(path: pathlib.Path, /, *, deposit: dict, now: str) -> None:
    with h5py.File(path, "r+") as file:
        replace(file, "session_description", data=SESSION_DESCRIPTION, dtype=TEXT)
        for name, text in DESCRIPTIONS.items():
            file[name].attrs["description"] = text
        for name in TURN_ALIGNED:
            # The deposit's plot_Figure2.m draws both on the window of the theta series, from 3 s before a turn.
            starting = file[name]["starting_time"]
            starting[()] = -3.0
        file[TURN_ALIGNED[0]]["data"].attrs["unit"] = "m/s"
        general = file["general"]
        for key, value in GENERAL.items():
            general.create_dataset(key, data=value, dtype=TEXT)
        general.create_dataset("keywords", data=KEYWORDS, dtype=TEXT)
        general.create_dataset("related_publications", data=PUBLICATIONS, dtype=TEXT)
        add_control_reconstruction(file, deposit)
        add_turns_and_segments(file, deposit)
        created = [value.decode() for value in file["file_create_date"][()]] + [now]
        replace(file, "file_create_date", data=created, dtype=TEXT)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("original", type=pathlib.Path)
    parser.add_argument("corrected", type=pathlib.Path)
    arguments = parser.parse_args()
    deposit = navigation.deposit.arrays(navigation.deposit.fetch())
    arguments.corrected.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(arguments.original, arguments.corrected)
    now = datetime.datetime.now(datetime.timezone.utc).isoformat()
    correct(arguments.corrected, deposit=deposit, now=now)
    print(f"Wrote {arguments.corrected}")


if __name__ == "__main__":
    main()
