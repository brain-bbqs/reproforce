"""
Register the original files of EMBER Dandiset 000463 in the lab's staging Dandiset, EMBER Dandiset 000528.

000696 holds the files of 000463 as they were before its videos were re-encoded and its NWB files rewritten: the
NWB files and the AVI segments they name. 000528 keeps such originals under ``sourcedata/raw/``. For every asset
of 000696, this script registers an asset of 000528 at ``sourcedata/raw/mouse_food_sniff_source/{path}`` that
holds the same blob. The archive stores a file once, by its checksum, however many assets hold it, so this moves
no data, and a blob stays for as long as one asset holds it: once every file is registered, 000696 can be removed
without losing one.

Assets already in 000528 are skipped, so the script can be run again. It needs an API key of an owner of 000528
in ``EMBER_DANDI_API_KEY``. Run from the repository root, for every file or for the paths of 000696 named:

    python gao-shepherd-2026/code/dandiset-000463/register_sourcedata.py
    python gao-shepherd-2026/code/dandiset-000463/register_sourcedata.py sub-X/sub-X_ses-Y_image.nwb
"""

import argparse

import archive

SOURCE = "000696"
TARGET = "000528"
FOLDER = "sourcedata/raw/mouse_food_sniff_source"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("paths", nargs="*", help=f"Paths of assets of {SOURCE}; every asset when none is named")
    arguments = parser.parse_args()

    originals = archive.list_assets(SOURCE, metadata=True)
    unknown = sorted(set(arguments.paths) - {asset["path"] for asset in originals})
    if unknown:
        raise SystemExit(f"Not in {SOURCE}: " + ", ".join(unknown))
    originals = [asset for asset in originals if not arguments.paths or asset["path"] in arguments.paths]

    held = {asset["path"]: asset["blob"] for asset in archive.list_assets(TARGET, glob=f"{FOLDER}/*")}
    added = 0
    for asset in originals:
        path = f"{FOLDER}/{asset['path']}"
        if held.get(path) == asset["blob"]:
            continue
        if path in held:
            raise RuntimeError(f"{TARGET} holds another file at {path}")
        archive.register(dandiset=TARGET, blob=asset["blob"], metadata={**asset["metadata"], "path": path})
        added += 1

    registered = {
        asset["path"]: (asset["blob"], asset["size"]) for asset in archive.list_assets(TARGET, glob=f"{FOLDER}/*")
    }
    missing = [
        asset["path"]
        for asset in originals
        if registered.get(f"{FOLDER}/{asset['path']}") != (asset["blob"], asset["size"])
    ]
    size = sum(asset["size"] for asset in originals)
    print(f"{len(originals)} files ({size / 1e12:.3f} TB) of {SOURCE}; registered {added} in {TARGET} under {FOLDER}/")
    print(
        f"{len(originals) - len(missing)} are now held by {TARGET} with the same blob and size; {len(missing)} are not"
    )
    if missing:
        raise SystemExit("Not registered: " + ", ".join(missing[:5]))


if __name__ == "__main__":
    main()
