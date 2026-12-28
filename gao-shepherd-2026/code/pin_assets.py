"""
Pin the Dandiset assets a capsule reads into its ``sourcedata/`` manifest.

A capsule's ``dataset_description.json`` names, under ``Capsule.assets``, the glob patterns of the assets it reads.
This script asks the archive for the current assets of the Dandiset, keeps those that match, and writes
``sourcedata/dandiset-{id}_assets.tsv`` with the asset ID, blob ID, size and SHA-256 of each. Run it from the
repository root, after the Dandiset changes or when a capsule is added:

    python gao-shepherd-2026/code/pin_assets.py fig1k-sniff-inspiration-latency
    python gao-shepherd-2026/code/pin_assets.py --all

Pinning is deliberately not part of a capsule's run: a run reads only what its manifest already names.
"""

import argparse
import fnmatch
import json
import pathlib

import foodsniff.dandiset

PROJECT = pathlib.Path(__file__).resolve().parent.parent
CAPSULES = PROJECT / "capsules"
SIDECAR = {
    "path": {"Description": "The asset's path within the Dandiset."},
    "asset_id": {"Description": "The archive's identifier of the asset, which changes when the asset is replaced."},
    "blob": {"Description": "The archive's identifier of the asset's content."},
    "size": {"Description": "The size of the content.", "Units": "B"},
    "sha256": {"Description": "The SHA-256 digest of the content, which a run checks after downloading it."},
    "dandi_etag": {"Description": "The multipart ETag the archive computed for the content."},
    "url": {"Description": "Where the content downloads from, on the archive's open S3 bucket."},
}


def pin(capsule: pathlib.Path, /, *, assets: dict[str, list[dict]]) -> int:
    description = json.loads((capsule / "dataset_description.json").read_text())
    specification = description["Capsule"]
    dandiset = specification["dandiset"]
    if dandiset not in assets:
        assets[dandiset] = foodsniff.dandiset.list_assets(dandiset=dandiset)
    rows = [
        row
        for row in assets[dandiset]
        if any(fnmatch.fnmatch(row["path"], pattern) for pattern in specification["assets"])
    ]
    manifest = capsule / "sourcedata" / f"dandiset-{dandiset}_assets.tsv"
    foodsniff.dandiset.write_manifest(rows, path=manifest)
    manifest.with_suffix(".json").write_text(json.dumps(SIDECAR, indent=2) + "\n")
    return len(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("capsules", nargs="*", help="Names of capsule directories under gao-shepherd-2026/capsules/")
    parser.add_argument("--all", action="store_true", help="Pin every capsule")
    arguments = parser.parse_args()
    names = sorted(path.name for path in CAPSULES.iterdir() if path.is_dir()) if arguments.all else arguments.capsules
    assets: dict[str, list[dict]] = {}
    for name in names:
        count = pin(CAPSULES / name, assets=assets)
        print(f"{name}: pinned {count} assets")


if __name__ == "__main__":
    main()
