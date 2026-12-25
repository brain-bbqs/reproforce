"""Read one session of EMBER Dandiset 000463 from its NWB file.

The files hold up to three kinds of data, and not every file holds all of them:

- ``acquisition/AnalogInput``, whose first channel is the intranasal thermistor;
- ``acquisition/DigitalInput``, whose first channel is the camera exposure TTL and whose second is the laser trigger;
- ``processing/behavior/PoseEstimationDeepLabCut``, 22 keypoints tracked in the bottom-view video.

The files of the draft Dandiset store the two acquisition arrays with channels as the first axis, or with no channel
axis at all, where NWB puts time first. ``time_first`` accepts either, so the same code reads the files before and
after that is corrected.
"""

import dataclasses
import pathlib

import h5py
import numpy

POSE_GROUP = "processing/behavior/PoseEstimationDeepLabCut"
SERIES_PREFIX = "PoseEstimationSeries"
THERMISTOR_CHANNEL = 0
EXPOSURE_CHANNEL = 0
LASER_CHANNEL = 1
# A thermistor that is connected swings by more than a volt. Channels left unconnected stay within millivolts.
MINIMUM_THERMISTOR_SPREAD = 0.05


@dataclasses.dataclass
class Session:
    path: str
    identifier: str
    subject: str
    session_start_time: str
    session_description: str
    age: str | None
    sex: str | None
    pose_times: numpy.ndarray | None = None
    pose: dict[str, numpy.ndarray] = dataclasses.field(default_factory=dict)
    confidence: dict[str, numpy.ndarray] = dataclasses.field(default_factory=dict)
    pose_clock: str | None = None
    analog: numpy.ndarray | None = None
    analog_rate: float | None = None
    digital: numpy.ndarray | None = None
    digital_rate: float | None = None

    @property
    def has_pose(self) -> bool:
        return self.pose_times is not None

    @property
    def has_thermistor(self) -> bool:
        if self.analog is None:
            return False
        low, high = numpy.percentile(self.analog[:, THERMISTOR_CHANNEL], [1, 99])
        return bool(high - low > MINIMUM_THERMISTOR_SPREAD)

    @property
    def thermistor(self) -> numpy.ndarray:
        return self.analog[:, THERMISTOR_CHANNEL]

    @property
    def laser(self) -> numpy.ndarray | None:
        if self.digital is None or self.digital.shape[1] <= LASER_CHANNEL:
            return None
        return self.digital[:, LASER_CHANNEL]


def time_first(array: numpy.ndarray, /) -> numpy.ndarray:
    """A two-dimensional view with time as the first axis, whichever way the file stored it."""
    if array.ndim == 1:
        return array[:, None]
    if array.shape[0] < array.shape[1]:
        return array.T
    return array


def text(value, /) -> str:
    if isinstance(value, bytes):
        return value.decode()
    return str(value)


def read_session(path: pathlib.Path | str, /, *, pose: bool = True, acquisition: bool = True) -> Session:
    with h5py.File(path, "r") as file:
        subject = file["general/subject"]
        session = Session(
            path=str(path),
            identifier=text(file["identifier"][()]),
            subject=text(subject["subject_id"][()]),
            session_start_time=text(file["session_start_time"][()]),
            session_description=text(file["session_description"][()]),
            age=text(subject["age"][()]) if "age" in subject else None,
            sex=text(subject["sex"][()]) if "sex" in subject else None,
        )
        if pose and POSE_GROUP in file:
            group = file[POSE_GROUP]
            names = sorted(key for key in group if key.startswith(SERIES_PREFIX))
            first = group[names[0]]
            if "timestamps" in first:
                session.pose_times = first["timestamps"][()]
                session.pose_clock = "timestamps"
            else:
                start = float(first["starting_time"][()])
                rate = float(first["starting_time"].attrs["rate"])
                session.pose_times = start + numpy.arange(first["data"].shape[0]) / rate
                session.pose_clock = "rate"
            for name in names:
                keypoint = name[len(SERIES_PREFIX) :]
                session.pose[keypoint] = group[name]["data"][()]
                session.confidence[keypoint] = group[name]["confidence"][()]
        if acquisition and "acquisition/AnalogInput" in file:
            series = file["acquisition/AnalogInput"]
            session.analog = time_first(series["data"][()])
            session.analog_rate = float(series["starting_time"].attrs["rate"])
        if acquisition and "acquisition/DigitalInput" in file:
            series = file["acquisition/DigitalInput"]
            session.digital = time_first(series["data"][()])
            session.digital_rate = float(series["starting_time"].attrs["rate"])
    return session
