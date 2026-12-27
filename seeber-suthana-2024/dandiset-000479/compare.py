"""
Compare two NWB files object by object, and write every difference.

Walks both HDF5 trees and compares every group, dataset and attribute, apart from the cached specifications.
Object references are compared by the path they point to. Run from the repository root:

    python seeber-suthana-2024/dandiset-000479/compare.py original.nwb other.nwb --out differences.tsv

The table has one row per difference: the path, what differs (``only in first``, ``only in second``, ``shape``,
``values``, ``attribute``), and both values where they are short. It ends with the counts of what was compared.
"""

import argparse
import csv
import pathlib

import h5py
import numpy

SKIPPED = ("specifications",)


def plain(file: h5py.File, value, /):
    """A value in a form that compares across files: references as paths, bytes as text."""
    if isinstance(value, h5py.Reference):
        return f"-> {file[value].name}" if value else "-> (null)"
    if isinstance(value, bytes):
        return value.decode()
    if isinstance(value, numpy.ndarray):
        if value.dtype.kind == "O":
            return [plain(file, item) for item in value.ravel()]
        if value.dtype.names:
            return [[plain(file, field) for field in row] for row in value.ravel()]
        return value
    if isinstance(value, numpy.generic):
        return value.item()
    return value


def same(first, second, /) -> bool:
    if isinstance(first, numpy.ndarray) or isinstance(second, numpy.ndarray):
        first, second = numpy.asarray(first), numpy.asarray(second)
        return first.shape == second.shape and bool(numpy.array_equal(first, second, equal_nan=first.dtype.kind == "f"))
    return first == second


def short(value, /) -> str:
    text = str(value.tolist() if isinstance(value, numpy.ndarray) else value).replace("\n", " ").replace("\t", " ")
    return text if len(text) <= 160 else text[:157] + "..."


def objects(file: h5py.File, /) -> dict[str, h5py.Group | h5py.Dataset]:
    found = {"/": file}
    file.visititems(lambda name, item: found.__setitem__("/" + name, item))
    kept = {name: item for name, item in found.items() if not name.strip("/").startswith(SKIPPED)}
    return kept


def compare(first_path: pathlib.Path, second_path: pathlib.Path, /) -> tuple[list[dict], dict]:
    rows = []
    counts = {"groups": 0, "datasets": 0, "attributes": 0, "values": 0}
    with h5py.File(first_path, "r") as first, h5py.File(second_path, "r") as second:
        ours, theirs = objects(first), objects(second)
        for name in sorted(set(ours) | set(theirs)):
            if name not in theirs or name not in ours:
                kind = "only in first" if name in ours else "only in second"
                rows.append({"path": name, "difference": kind, "first": "", "second": ""})
                continue
            a, b = ours[name], theirs[name]
            if isinstance(a, h5py.Dataset) != isinstance(b, h5py.Dataset):
                rows.append({"path": name, "difference": "kind", "first": type(a).__name__, "second": type(b).__name__})
                continue
            if isinstance(a, h5py.Dataset):
                counts["datasets"] += 1
                counts["values"] += int(a.size)
                if a.shape != b.shape:
                    rows.append({"path": name, "difference": "shape", "first": a.shape, "second": b.shape})
                elif not same(plain(first, a[()]), plain(second, b[()])):
                    rows.append(
                        {
                            "path": name,
                            "difference": "values",
                            "first": short(plain(first, a[()])),
                            "second": short(plain(second, b[()])),
                        }
                    )
            else:
                counts["groups"] += 1
            for key in sorted(set(a.attrs) | set(b.attrs)):
                counts["attributes"] += 1
                left = plain(first, a.attrs[key]) if key in a.attrs else "(absent)"
                right = plain(second, b.attrs[key]) if key in b.attrs else "(absent)"
                if not same(left, right):
                    rows.append(
                        {
                            "path": f"{name}@{key}",
                            "difference": "attribute",
                            "first": short(left),
                            "second": short(right),
                        }
                    )
    return rows, counts


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("first", type=pathlib.Path)
    parser.add_argument("second", type=pathlib.Path)
    parser.add_argument("--out", type=pathlib.Path, required=True)
    arguments = parser.parse_args()
    rows, counts = compare(arguments.first, arguments.second)
    with arguments.out.open("w", newline="") as file:
        writer = csv.DictWriter(
            file, fieldnames=["path", "difference", "first", "second"], delimiter="\t", lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(rows)} differences over {counts}")


if __name__ == "__main__":
    main()
