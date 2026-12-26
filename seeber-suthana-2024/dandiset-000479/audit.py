"""
Record what the NWB file of EMBER Dandiset 000479 holds.

Pins every asset of the draft Dandiset in ``assets.tsv``, fetches the file into the cache of ``stamped.dandiset``,
and writes ``contents.tsv``: one row per series, table column and metadata field, with its type, shape, unit, clock
and description as the file gives them. ``README.md`` in this directory reads it. Run from the repository root:

    PYTHONPATH=seeber-suthana-2024/code python seeber-suthana-2024/dandiset-000479/audit.py
"""

import pathlib

import h5py

import navigation.nwb
import stamped.dandiset
import stamped.tables

HERE = pathlib.Path(__file__).resolve().parent
DANDISET = "000479"


def attribute(item, key: str, /) -> str:
    value = item.attrs.get(key, "n/a")
    return navigation.nwb.text(value) if isinstance(value, (bytes, str)) else str(value)


def contents(path: pathlib.Path, /) -> list[dict]:
    rows = []
    with h5py.File(path, "r") as file:

        def visit(name: str, item) -> None:
            if name.startswith("specifications") or not isinstance(item, h5py.Dataset):
                return
            parent = item.parent
            series = name.endswith("/data")
            described = parent if series or "description" not in item.attrs else item
            clock = parent.get("starting_time") if series else None
            value = "n/a"
            if item.shape == () or (item.size <= 5 and item.dtype.kind == "O"):
                value = str(navigation.nwb.text(item[()]) if item.shape == () else navigation.nwb.strings(item))
            rows.append(
                {
                    "path": "/" + name,
                    "type": attribute(parent if series else item, "neurodata_type"),
                    "shape": "x".join(str(size) for size in item.shape) or "scalar",
                    "dtype": str(item.dtype),
                    "unit": attribute(item, "unit"),
                    "starting_time_s": float(clock[()]) if clock is not None else "n/a",
                    "rate_hz": float(clock.attrs["rate"]) if clock is not None else "n/a",
                    "value": value,
                    "description": attribute(described, "description").replace("\n", " "),
                }
            )

        file.visititems(visit)
    return rows


def main() -> None:
    manifest = HERE / "assets.tsv"
    stamped.dandiset.write_manifest(stamped.dandiset.list_assets(dandiset=DANDISET, glob="*"), path=manifest)
    files = stamped.dandiset.fetch(manifest)
    stamped.tables.write_table(contents(files[navigation.nwb.ASSET]), path=HERE / "contents.tsv")


if __name__ == "__main__":
    main()
