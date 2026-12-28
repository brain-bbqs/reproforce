"""
Rewrite one NWB file of EMBER Dandiset 000463 with its mechanical packaging errors corrected.

Everything is copied as it is, object IDs included, except:

- ``acquisition/AnalogInput/data`` and ``acquisition/DigitalInput/data`` are stored with time as the first axis,
  as NWB requires, where the Dandiset stores channels first. Their descriptions say "Column" where they said "Row",
  the third digital channel is no longer also called "Row 2", and a description names only the channels its series
  holds: one, without a column number, for the analog series of one channel, and two for the digital series of two;
- both arrays are chunked and compressed with gzip, which they were not;
- the paths in ``external_file`` of the ``ImageSeries`` use forward slashes, so that they resolve on every system;
- with ``--video``, the ``ImageSeries`` names that one combined video in place of its segments, with one timestamp
  per frame (see ``reencode_videos.py``);
- ``file_create_date`` gains the time of this rewrite.

Nothing is dropped, renamed or reinterpreted. What needs the authors' word is listed in ``README.md``.

    python gao-shepherd-2026/code/dandiset-000463/repackage.py in.nwb out.nwb
    python gao-shepherd-2026/code/dandiset-000463/repackage.py in.nwb out.nwb --video sub-X_ses-Y_image/video.mp4 --frames 18000
"""

import argparse
import datetime
import pathlib
import re

import h5py
import numpy

SERIES = ("AnalogInput", "DigitalInput")
FRAME_RATE = 300.0
POSE = "processing/behavior/PoseEstimationDeepLabCut"
CHUNK_SAMPLES = 1 << 18
NEXT_CHANNEL = re.compile(r"[,;]\s*Column (\d+):")


def corrected_description(description: str, /, *, shape: tuple[int, ...]) -> str:
    """A series' description with "Column" for "Row", naming only the channels the series holds.

    ``shape`` is that of the series' data with time first. Every file of the Dandiset describes two analog and
    three digital channels, however many it holds. A series without a channel axis is described by its one channel
    alone, with no column number.
    """
    corrected = description.replace(";Row 2: miniscope", "; Row 3: miniscope").replace("Row ", "Column ")
    channels = shape[1] if len(shape) > 1 else 1
    absent = [match for match in NEXT_CHANNEL.finditer(corrected) if int(match[1]) > channels]
    if absent:
        corrected = corrected[: absent[0].start()]
    if len(shape) == 1:
        corrected = corrected.removeprefix("Column 1: ")
    return corrected


def copy_attributes(*, source: h5py.HLObject, target: h5py.HLObject) -> None:
    for name, value in source.attrs.items():
        target.attrs[name] = value


def copy_series(*, source: h5py.Group, target: h5py.Group) -> None:
    """A TimeSeries with its data time first, chunked and compressed, and everything else as it was."""
    copy_attributes(source=source, target=target)
    for name in source:
        if name != "data":
            source.copy(name, target, name)
    data = source["data"][()]
    if data.ndim == 2 and data.shape[0] < data.shape[1]:
        data = numpy.ascontiguousarray(data.T)
    if "description" in target.attrs:
        target.attrs["description"] = corrected_description(str(source.attrs["description"]), shape=data.shape)
    chunks = (min(CHUNK_SAMPLES, data.shape[0]), *data.shape[1:])
    written = target.create_dataset(
        "data", data=data, chunks=chunks, compression="gzip", compression_opts=4, shuffle=True
    )
    copy_attributes(source=source["data"], target=written)


def copy_image_series(
    *, source: h5py.Group, target: h5py.Group, video: str | None, times: numpy.ndarray | None
) -> None:
    """An ImageSeries with forward slashes in its paths, or with the one combined video in place of its segments.

    With ``video``, the series names that file alone, from frame 0. Its ``timestamps`` hold one time per frame,
    on the acquisition clock, where the file gave one per segment. Without acquisition channels the series gets
    a starting time of 0 and the camera's nominal rate, as the pose estimation of such a file has.
    """
    copy_attributes(source=source, target=target)
    replaced = ("external_file", "timestamps", "starting_time") if video else ("external_file",)
    for name in source:
        if name not in replaced:
            source.copy(name, target, name)
    paths = [path.decode() if isinstance(path, bytes) else path for path in source["external_file"][()]]
    paths = [video] if video else [path.replace("\\", "/") for path in paths]
    written = target.create_dataset("external_file", data=paths, dtype=h5py.string_dtype(encoding="utf-8"))
    copy_attributes(source=source["external_file"], target=written)
    if not video:
        return
    written.attrs["starting_frame"] = numpy.zeros(1, dtype=source["external_file"].attrs["starting_frame"].dtype)
    if times is not None:
        stamps = target.create_dataset("timestamps", data=times)
        stamps.attrs["interval"] = numpy.int32(1)
        stamps.attrs["unit"] = "seconds"
    else:
        start = target.create_dataset("starting_time", data=0.0)
        start.attrs["rate"] = numpy.float32(FRAME_RATE)
        start.attrs["unit"] = "seconds"


def frame_times(source: h5py.File, /, *, frames: int) -> numpy.ndarray | None:
    """The time of each of the video's frames on the acquisition clock, where the file holds that clock.

    The pose estimation has one row for each frame of the video, so where it carries timestamps those are the
    frames' times. They are the falling edges of the first digital channel, at each of which a frame is exposed,
    and in the sessions whose video outlasts those edges they go on past the last one. A file with the digital
    channel and no such timestamps gets the edges themselves. A video with more frames than it has times gets
    the further times at the median interval. A file without acquisition channels has no such clock.
    """
    pose = source.get(POSE, {})
    digital = source.get("acquisition/DigitalInput")
    clocks = sorted(name for name in pose if isinstance(pose[name], h5py.Group) and "timestamps" in pose[name])
    if clocks:
        times = pose[clocks[0]]["timestamps"][()]
    elif digital is not None:
        data = digital["data"][()]
        exposure = data[0] if data.shape[0] < data.shape[-1] else data[:, 0]
        rate = float(digital["starting_time"].attrs["rate"])
        edges = numpy.flatnonzero(numpy.diff(exposure.astype(numpy.int8)) == -1)
        times = float(digital["starting_time"][()]) + edges / rate
    else:
        return None
    if len(times) < frames:
        interval = float(numpy.median(numpy.diff(times)))
        times = numpy.concatenate([times, times[-1] + interval * numpy.arange(1, frames - len(times) + 1)])
    return times[:frames]


def repackage(
    *, source_path: pathlib.Path, target_path: pathlib.Path, video: str | None = None, frames: int | None = None
) -> None:
    target_path.parent.mkdir(parents=True, exist_ok=True)
    with h5py.File(source_path, "r") as source, h5py.File(target_path, "w") as target:
        times = frame_times(source, frames=frames) if video else None
        for name in source:
            if name == "acquisition":
                acquisition = target.create_group(name)
                copy_attributes(source=source[name], target=acquisition)
                for child in source[name]:
                    group = source[name][child]
                    if child in SERIES:
                        copy_series(source=group, target=acquisition.create_group(child))
                    elif "external_file" in group:
                        copy_image_series(
                            source=group, target=acquisition.create_group(child), video=video, times=times
                        )
                    else:
                        source[name].copy(child, acquisition, child)
            elif name == "file_create_date":
                dates = [date.decode() if isinstance(date, bytes) else date for date in source[name][()]]
                dates.append(datetime.datetime.now().astimezone().isoformat())
                written = target.create_dataset(
                    name, data=dates, dtype=h5py.string_dtype(encoding="utf-8"), maxshape=(None,)
                )
                copy_attributes(source=source[name], target=written)
            else:
                source.copy(name, target, name)
        copy_attributes(source=source, target=target)
        # The root's reference to the cached specifications must point into the new file.
        target.attrs[".specloc"] = target["specifications"].ref


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("source", type=pathlib.Path, help="An NWB file of the Dandiset")
    parser.add_argument("target", type=pathlib.Path, help="Where to write the corrected file")
    parser.add_argument("--video", help="The combined video, relative to the NWB file, that replaces the segments")
    parser.add_argument("--frames", type=int, help="The number of frames of the combined video")
    arguments = parser.parse_args()
    if arguments.video and not arguments.frames:
        parser.error("--video needs --frames")
    repackage(
        source_path=arguments.source, target_path=arguments.target, video=arguments.video, frames=arguments.frames
    )


if __name__ == "__main__":
    main()
