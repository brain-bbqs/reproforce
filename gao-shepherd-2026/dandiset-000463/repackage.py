"""
Rewrite one NWB file of EMBER Dandiset 000463 with its mechanical packaging errors corrected.

Everything is copied as it is, object IDs included, except:

- ``acquisition/AnalogInput/data`` and ``acquisition/DigitalInput/data`` are stored with time as the first axis,
  as NWB requires, where the Dandiset stores channels first. Their descriptions say "Column" where they said "Row",
  and the third digital channel is no longer also called "Row 2".
- both arrays are chunked and compressed with gzip, which they were not;
- the paths in ``external_file`` of the ``ImageSeries`` use forward slashes, so that they resolve on every system;
- ``file_create_date`` gains the time of this rewrite.

Nothing is dropped, renamed or reinterpreted. What needs the authors' word is listed in ``README.md``.

    python gao-shepherd-2026/dandiset-000463/repackage.py in.nwb out.nwb
"""

import argparse
import datetime
import pathlib

import h5py
import numpy

SERIES = ("AnalogInput", "DigitalInput")
CHUNK_SAMPLES = 1 << 18


def corrected_description(description: str, /) -> str:
    corrected = description.replace(";Row 2: miniscope", "; Row 3: miniscope").replace("Row ", "Column ")
    return corrected


def copy_attributes(*, source: h5py.HLObject, target: h5py.HLObject) -> None:
    for name, value in source.attrs.items():
        target.attrs[name] = value


def copy_series(*, source: h5py.Group, target: h5py.Group) -> None:
    """A TimeSeries with its data time first, chunked and compressed, and everything else as it was."""
    copy_attributes(source=source, target=target)
    if "description" in target.attrs:
        target.attrs["description"] = corrected_description(str(source.attrs["description"]))
    for name in source:
        if name != "data":
            source.copy(name, target, name)
    data = source["data"][()]
    if data.ndim == 2 and data.shape[0] < data.shape[1]:
        data = numpy.ascontiguousarray(data.T)
    chunks = (min(CHUNK_SAMPLES, data.shape[0]), *data.shape[1:])
    written = target.create_dataset(
        "data", data=data, chunks=chunks, compression="gzip", compression_opts=4, shuffle=True
    )
    copy_attributes(source=source["data"], target=written)


def copy_image_series(*, source: h5py.Group, target: h5py.Group) -> None:
    """An ImageSeries with forward slashes in the paths of its external files."""
    copy_attributes(source=source, target=target)
    for name in source:
        if name != "external_file":
            source.copy(name, target, name)
    paths = [path.decode() if isinstance(path, bytes) else path for path in source["external_file"][()]]
    written = target.create_dataset(
        "external_file", data=[path.replace("\\", "/") for path in paths], dtype=h5py.string_dtype(encoding="utf-8")
    )
    copy_attributes(source=source["external_file"], target=written)


def repackage(*, source_path: pathlib.Path, target_path: pathlib.Path) -> None:
    with h5py.File(source_path, "r") as source, h5py.File(target_path, "w") as target:
        for name in source:
            if name == "acquisition":
                acquisition = target.create_group(name)
                copy_attributes(source=source[name], target=acquisition)
                for child in source[name]:
                    group = source[name][child]
                    if child in SERIES:
                        copy_series(source=group, target=acquisition.create_group(child))
                    elif "external_file" in group:
                        copy_image_series(source=group, target=acquisition.create_group(child))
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
    arguments = parser.parse_args()
    arguments.target.parent.mkdir(parents=True, exist_ok=True)
    repackage(source_path=arguments.source, target_path=arguments.target)


if __name__ == "__main__":
    main()
