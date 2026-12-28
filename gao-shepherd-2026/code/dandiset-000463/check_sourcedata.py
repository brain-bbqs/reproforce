"""
Check that the staging Dandiset keeps every original file of EMBER Dandiset 000463.

The original files, as they were before the videos were re-encoded and the NWB files rewritten, are registered in
EMBER Dandiset 000528 under ``sourcedata/raw/mouse_food_sniff_source/`` (see ``register_sourcedata.py``). This
script checks that each original NWB file is there with the blob, size and SHA-256 that ``assets_original.tsv``
records, downloads a few of them to check the SHA-256 of what is served, and checks that every video segment an
original NWB file names is there at the path it names, with the count and size that ``videos.tsv`` gives for the
session. It needs the original NWB files in the cache of ``foodsniff.dandiset`` and, since 000528 is embargoed, an
owner's API key in ``EMBER_DANDI_API_KEY``. Run from the repository root:

    PYTHONPATH=gao-shepherd-2026/code python gao-shepherd-2026/code/dandiset-000463/check_sourcedata.py
"""

import collections
import csv
import hashlib
import pathlib
import random
import urllib.request

import archive
import h5py

import foodsniff.dandiset
import foodsniff.nwb

TABLES = pathlib.Path(__file__).resolve().parents[2] / "dandiset-000463"
STAGING = "000528"
FOLDER = "sourcedata/raw/mouse_food_sniff_source/"
DOWNLOADS = 3


def read(name: str, /) -> list[dict]:
    with (TABLES / name).open(newline="") as file:
        rows = list(csv.DictReader(file, delimiter="\t"))
    return rows


def served_sha256(asset: dict, /) -> str:
    digest = hashlib.sha256()
    with urllib.request.urlopen(f"{archive.API}/assets/{asset['asset_id']}/download/", timeout=600) as response:
        while chunk := response.read(1 << 20):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> None:
    originals = read("assets_original.tsv")
    held = {
        asset["path"].removeprefix(FOLDER): asset
        for asset in archive.list_assets(STAGING, glob=f"{FOLDER}*", metadata=True)
    }
    kinds = collections.Counter(pathlib.PurePosixPath(path).suffix for path in held)
    size = sum(asset["size"] for asset in held.values())
    print(f"{len(held)} files under {FOLDER} of {STAGING}: {dict(kinds)}, {size / 1e9:.1f} GB")

    same = [
        row["path"]
        for row in originals
        if row["path"] in held
        and held[row["path"]]["blob"] == row["blob"]
        and held[row["path"]]["size"] == int(row["size"])
        and held[row["path"]]["metadata"]["digest"]["dandi:sha2-256"] == row["sha256"]
    ]
    print(f"original NWB files held with their blob, size and SHA-256: {len(same)} of {len(originals)}")
    for row in random.Random(0).sample(originals, DOWNLOADS):
        print(f"served with its SHA-256: {served_sha256(held[row['path']]) == row['sha256']} ({row['path']})")

    cache = foodsniff.dandiset.cache_directory()
    sessions = {row["session"]: row for row in read("videos.tsv")}
    named = absent = 0
    counted = collections.Counter()
    for row in originals:
        with h5py.File(cache / row["sha256"], "r") as file:
            names = [
                foodsniff.nwb.text(name)
                for series in file["acquisition"].values()
                if "external_file" in series
                for name in series["external_file"][()]
            ]
        segments = [str(pathlib.PurePosixPath(row["path"]).parent / name.replace("\\", "/")) for name in names]
        named += len(segments)
        absent += sum(segment not in held for segment in segments)
        if segments:
            session = sessions[row["path"].removesuffix(".nwb")]
            total = sum(held[segment]["size"] for segment in segments if segment in held)
            counted[len(segments) == int(session["segments"]) and total == int(session["segment_bytes"])] += 1
    print(f"video segments the original NWB files name: {named}, of which not held at the path named: {absent}")
    print(f"sessions whose segments have the count and size of videos.tsv: {counted[True]} of {sum(counted.values())}")


if __name__ == "__main__":
    main()
