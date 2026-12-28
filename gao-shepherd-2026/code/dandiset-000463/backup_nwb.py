"""
Keep the original NWB files of EMBER Dandiset 000463 in EMBER Dandiset 000696, beside the original videos.

``assets_original.tsv`` lists the NWB assets of 000463 as they were before they were replaced. For each, this script
reads the metadata the archive still records for that asset, and registers an asset of 000696 at the same path that
holds the same blob. The archive stores a file once, by its checksum, however many assets hold it, so this moves no
data. It works for as long as the archive keeps the blob of a replaced asset, which nothing obliges it to do.

Assets already in 000696 are skipped, so the script can be run again. It needs an API key of an owner of 000696
in ``EMBER_DANDI_API_KEY``. Run from the repository root, for every file or for the paths named:

    python gao-shepherd-2026/code/dandiset-000463/backup_nwb.py
    python gao-shepherd-2026/code/dandiset-000463/backup_nwb.py sub-X/sub-X_ses-Y_image.nwb
"""

import argparse
import csv
import pathlib

import archive

TABLES = pathlib.Path(__file__).resolve().parents[2] / "dandiset-000463"
BACKUP = "000696"


def identity(*, path: str, blob: str, size: int, sha256: str) -> tuple:
    return (path, blob, size, sha256)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("paths", nargs="*", help="Paths of original NWB files; every file when none is named")
    arguments = parser.parse_args()

    with (TABLES / "assets_original.tsv").open(newline="") as file:
        originals = [row for row in csv.DictReader(file, delimiter="\t")]
    unknown = sorted(set(arguments.paths) - {row["path"] for row in originals})
    if unknown:
        raise SystemExit("Not in assets_original.tsv: " + ", ".join(unknown))
    originals = [row for row in originals if not arguments.paths or row["path"] in arguments.paths]
    expected = {
        row["path"]: identity(path=row["path"], blob=row["blob"], size=int(row["size"]), sha256=row["sha256"])
        for row in originals
    }

    held = {asset["path"]: asset["blob"] for asset in archive.list_assets(BACKUP)}
    added = 0
    for row in originals:
        if held.get(row["path"]) == row["blob"]:
            continue
        if row["path"] in held:
            raise RuntimeError(f"{BACKUP} holds another file at {row['path']}")
        record = archive.call("GET", f"{archive.API}/assets/{row['asset_id']}/info/")
        recorded = identity(
            path=record["path"],
            blob=record["blob"],
            size=record["size"],
            sha256=record["metadata"]["digest"]["dandi:sha2-256"],
        )
        if recorded != expected[row["path"]]:
            raise RuntimeError(f"The archive's record of asset {row['asset_id']} is not that of {row['path']}")
        archive.register(dandiset=BACKUP, blob=row["blob"], metadata=record["metadata"])
        added += 1

    backed = {
        asset["path"]: identity(
            path=asset["path"],
            blob=asset["blob"],
            size=asset["size"],
            sha256=asset["metadata"]["digest"]["dandi:sha2-256"],
        )
        for asset in archive.list_assets(BACKUP, glob="*.nwb", metadata=True)
    }
    missing = [path for path in expected if backed.get(path) != expected[path]]
    size = sum(int(row["size"]) for row in originals)
    print(f"{len(originals)} original NWB files ({size / 1e9:.2f} GB); registered {added} in {BACKUP}")
    print(
        f"{len(originals) - len(missing)} are now held by {BACKUP} with the same blob, size and SHA-256; "
        f"{len(missing)} are not"
    )
    if missing:
        raise SystemExit("Not backed up: " + ", ".join(missing[:5]))


if __name__ == "__main__":
    main()
