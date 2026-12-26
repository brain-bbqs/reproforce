"""The arguments of a capsule's ``code/claim.py`` and the tab-separated tables it reads and writes."""

import argparse
import csv
import pathlib

import numpy


def arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=pathlib.Path, required=True, help="The capsule's pinned asset manifest")
    parser.add_argument("--out", type=pathlib.Path, required=True, help="The capsule's derivatives directory")
    parsed = parser.parse_args()
    parsed.out.mkdir(parents=True, exist_ok=True)
    return parsed


def read_table(path: pathlib.Path, /) -> list[dict]:
    with path.open(newline="") as file:
        rows = list(csv.DictReader(file, delimiter="\t"))
    return rows


def write_table(rows: list[dict], /, *, path: pathlib.Path) -> None:
    """A tab-separated table with the columns of its first row, numbers written with ten significant digits."""
    if not rows:
        path.write_text("")
        return
    with path.open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]), delimiter="\t", lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow(
                {
                    key: (f"{value:.10g}" if isinstance(value, (float, numpy.floating)) else value)
                    for key, value in row.items()
                }
            )
