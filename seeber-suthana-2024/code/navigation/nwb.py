"""Read the one NWB file of EMBER Dandiset 000479 with h5py.

The file holds the arrays behind the figures of Seeber et al. (2025), which the authors deposited as MATLAB files
(Zenodo 10.5281/zenodo.13743052), and no recording. ``read`` returns them by what they are, so that a capsule does
not depend on how the conversion laid them out in tables. Where the file is silent or wrong about an array, the
docstring of the field says what the capsules assume (see ``dandiset-000479/README.md``).
"""

import dataclasses
import pathlib

import h5py
import numpy

RATE = 250.0
TURN_WINDOW_START = -3.0
CONDITIONS = ("real", "imagined", "control")
DIRECTIONS = ("left", "right")
ASSET = "sub-group/sub-group.nwb"


def text(value, /) -> str:
    decoded = value.decode() if isinstance(value, bytes) else str(value)
    return decoded


def strings(dataset: h5py.Dataset, /) -> list[str]:
    values = [text(value) for value in dataset[()]]
    return values


def ragged(table: h5py.Group, column: str, /) -> list[numpy.ndarray]:
    """The rows of a ragged column of a DynamicTable."""
    data = table[column][()]
    ends = table[f"{column}_index"][()].astype(int)
    starts = numpy.concatenate([[0], ends[:-1]])
    rows = [data[start:end] for start, end in zip(starts, ends)]
    return rows


@dataclasses.dataclass
class TurnAligned:
    """Group means around the turns of the routes, with time 0 at a turn."""

    time: numpy.ndarray
    theta: numpy.ndarray
    theta_sem: numpy.ndarray
    speed: numpy.ndarray
    angular_velocity: numpy.ndarray
    frequency: numpy.ndarray
    time_frequency: numpy.ndarray


@dataclasses.dataclass
class Figures:
    """Every array of the file, named by what it holds."""

    subjects: list[dict]
    electrodes: list[dict]
    instructed_routes: dict[str, numpy.ndarray]
    """Corner points of each instructed route, in metres, as columns (x, y)."""
    average_walks: dict[tuple[str, str], numpy.ndarray]
    """The average walk of (subject, direction), in metres, as columns (x, y), on a time base common to all subjects."""
    hippocampal_theta: dict[str, numpy.ndarray]
    """Fig. 2c: group mean theta of one left anterior hippocampal channel a participant, along each route."""
    turns: TurnAligned
    example_trials: numpy.ndarray
    """Fig. 3b: theta of one channel of participant 4, time by trials, time-warped to a common length."""
    consistency: dict[str, numpy.ndarray]
    """Fig. 3d: temporal consistency of each of the 18 channels, by condition."""
    walk_theta: dict[tuple[str, str], numpy.ndarray]
    """Fig. 3a,c: theta of (condition, direction) along the route."""
    route_model: dict[str, numpy.ndarray]
    """Fig. 4a: the route structure of each direction, as columns (cosine, -sine), on the time base of the walks."""
    reconstruction: dict[tuple[str, str], numpy.ndarray]
    """Fig. 4b,c: the reconstructed (cosine, -sine) of (condition, direction), on the time base of the walks.
    The file holds none for the control condition."""
    route_model_warped: dict[str, numpy.ndarray]
    """The route structure with every segment brought to one length, as columns (cosine, -sine)."""
    reconstruction_warped: dict[tuple[str, str], numpy.ndarray]
    """Fig. 4d,e: the reconstructed (cosine, -sine) of (condition, direction), segments brought to one length."""
    segment_samples: int
    """Samples of one segment in the warped arrays."""
    errors: dict[str, numpy.ndarray]
    """Fig. 4h: reconstruction error of each condition as an angle in radians, left route then right route."""
    error_vectors: dict[str, numpy.ndarray]
    """The same errors as the file stores them: complex numbers of length one."""
    error_bin_edges: numpy.ndarray
    histograms: dict[str, numpy.ndarray]
    """Fig. 4g: probability of (actual, estimated) relative position, by condition."""
    histogram_axis: numpy.ndarray
    segment_position: numpy.ndarray
    """Fig. 4f: relative position within a segment, in radians from 0 to 2 pi."""
    segment_theta: numpy.ndarray
    """Fig. 4f: theta by relative position, position by channel, channels in the order of ``electrodes``."""
    example_ieeg: numpy.ndarray
    example_theta: numpy.ndarray
    example_power: dict[str, numpy.ndarray]

    @property
    def channel_subjects(self) -> numpy.ndarray:
        subjects = numpy.array([electrode["subject"] for electrode in self.electrodes])
        return subjects


def by_labels(table: h5py.Group, column: str, /, *, labels: tuple[str, ...]) -> dict[tuple, numpy.ndarray]:
    """The rows of a ragged column, keyed by the values of the label columns."""
    keys = list(zip(*[strings(table[label]) for label in labels]))
    rows = dict(zip(keys, ragged(table, column)))
    return rows


def pair(rows: dict[tuple, numpy.ndarray], /, *, condition: str, direction: str) -> numpy.ndarray:
    """The (cosine, -sine) columns of one condition and direction."""
    columns = numpy.column_stack([rows[(condition, direction, "cosine")], rows[(condition, direction, "-sine")]])
    return columns


def read(path: pathlib.Path, /) -> Figures:
    with h5py.File(path, "r") as file:
        table = file["general/SubjectsTable"]
        subjects = [
            {"subject": subject, "age": age, "sex": sex, "species": species}
            for subject, age, sex, species in zip(
                strings(table["subject_id"]), strings(table["age"]), strings(table["sex"]), strings(table["species"])
            )
        ]
        table = file["general/extracellular_ephys/electrodes"]
        electrodes = [
            {"label": label, "subject": subject, "channel": int(channel), "location": location}
            for label, subject, channel, location in zip(
                strings(table["label"]),
                strings(table["paper_subject_id"]),
                table["chan_number"][()],
                strings(table["location"]),
            )
        ]

        table = file["processing/task/instructed_routes"]
        instructed = {
            direction: numpy.column_stack([table["x_coordinates"][row], table["y_coordinates"][row]])
            for row, direction in enumerate(strings(table["direction"]))
        }
        table = file["processing/behavior/average_walks"]
        x = by_labels(table, "x_coordinates", labels=("subject_id", "direction"))
        y = by_labels(table, "y_coordinates", labels=("subject_id", "direction"))
        walks = {key: numpy.column_stack([x[key], y[key]]) for key in x}

        table = file["processing/analysis/walking_spatial_theta"]
        hippocampal = {
            direction: values.ravel() for direction, values in zip(strings(table["direction"]), ragged(table, "theta"))
        }

        ecephys = file["processing/ecephys"]
        behavior = file["processing/behavior"]
        theta = ecephys["avg_theta_turns/data"][()].ravel()
        # The file gives the two behavioural series a starting time of 0. They are plotted on the window of the
        # theta series in the authors' plot_Figure2.m, from 3 s before a turn, which is what is used here.
        turns = TurnAligned(
            time=TURN_WINDOW_START + numpy.arange(len(theta)) / RATE,
            theta=theta,
            theta_sem=ecephys["avg_theta_turns_sem/data"][()].ravel(),
            speed=behavior["hip_speed/hip_speed_turns/data"][()].ravel(),
            angular_velocity=behavior["hip_angular_velocity/hip_angular_velocity_turns/data"][()].ravel(),
            frequency=ecephys["time_freq_turns/bands/band_mean"][()],
            time_frequency=ecephys["time_freq_turns/data"][()][:, 0, :],
        )

        analysis = file["processing/analysis"]
        table = analysis["corr_theta"]
        consistency = {
            condition: table["correlation"][row] for row, condition in enumerate(strings(table["condition"]))
        }
        walk_theta = by_labels(analysis["walk_theta"], "theta", labels=("walk_type", "direction"))

        rows = by_labels(
            analysis["route_models"], "theta_reconstruction", labels=("condition", "direction", "model_type")
        )
        route_model = {
            direction: pair(rows, condition="baseline_model", direction=direction) for direction in DIRECTIONS
        }
        reconstruction = {
            (condition, direction): pair(rows, condition=condition, direction=direction)
            for condition in ("real", "imagined")
            for direction in DIRECTIONS
        }
        rows = by_labels(
            analysis["reconstructed_route_rep"],
            "route_reconstruction",
            labels=("condition", "direction", "model_type"),
        )
        model_warped = {
            direction: pair(rows, condition="baseline_model", direction=direction) for direction in DIRECTIONS
        }
        warped = {
            (condition, direction): pair(rows, condition=condition, direction=direction)
            for condition in CONDITIONS
            for direction in DIRECTIONS
        }

        table = analysis["circular_reconstruction_error"]
        short = {"real": "walk", "imagined": "imag", "control": "ctrl"}
        errors, error_vectors = {}, {}
        for condition, name in short.items():
            parts = numpy.concatenate([table[f"err_{name}_{direction}"][()] for direction in DIRECTIONS])
            error_vectors[condition] = parts[:, 0] + 1j * parts[:, 1]
            errors[condition] = numpy.angle(error_vectors[condition])
        table = analysis["route_probability_maps"]
        histograms = {condition: table[f"H2D_{name}"][()] for condition, name in short.items()}
        table = analysis["rel_pos_theta"]
        segment_theta = numpy.column_stack([table[f"theta_{electrode['label']}"][()] for electrode in electrodes])

        figures = Figures(
            subjects=subjects,
            electrodes=electrodes,
            instructed_routes=instructed,
            average_walks=walks,
            hippocampal_theta=hippocampal,
            turns=turns,
            example_trials=ecephys["P4_theta_trials/data"][()],
            consistency=consistency,
            walk_theta=walk_theta,
            route_model=route_model,
            reconstruction=reconstruction,
            route_model_warped=model_warped,
            reconstruction_warped=warped,
            segment_samples=int(file["scratch/n_seg"][()]),
            errors=errors,
            error_vectors=error_vectors,
            error_bin_edges=analysis["circular_reconstruction_error/ph_ax"][()],
            histograms=histograms,
            histogram_axis=analysis["route_probability_maps/lin_ax"][()].ravel(),
            segment_position=table["segment_position"][()],
            segment_theta=segment_theta,
            example_ieeg=ecephys["processed_broadband_iEEG/data"][()],
            example_theta=ecephys["processed_theta_iEEG/data"][()],
            example_power={
                direction: ecephys[f"wavelet_power_{direction}_walks/data"][()][:, 0, :] for direction in DIRECTIONS
            },
        )
    return figures


def load(manifest: pathlib.Path, /) -> Figures:
    """The file the manifest pins, fetched and checked against its SHA-256, and read."""
    from stamped import dandiset

    files = dandiset.fetch(manifest)
    figures = read(files[ASSET])
    return figures
