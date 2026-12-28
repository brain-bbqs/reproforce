"""
Keep the original videos of EMBER Dandiset 000463 in EMBER Dandiset 000696.

For every AVI asset of 000463, registers an asset of 000696 at the same path that holds the same blob. The archive
stores a file once, by its checksum, however many assets hold it, so this moves no data, and it is what uploading
the same file to 000696 would do. A blob stays in the archive for as long as one asset holds it, so the originals
stay downloadable from 000696 after 000463 replaces them with combined, re-encoded videos.

Assets already in 000696 are skipped, so the script can be run again. It needs an API key of an owner of 000696
in ``EMBER_DANDI_API_KEY``. Run from the repository root:

    python gao-shepherd-2026/code/dandiset-000463/backup_videos.py
"""

import archive

SOURCE = "000463"
BACKUP = "000696"


def main() -> None:
    originals = archive.list_assets(SOURCE, glob="*.avi", metadata=True)
    held = {asset["path"]: asset["blob"] for asset in archive.list_assets(BACKUP)}
    added = 0
    for asset in originals:
        if held.get(asset["path"]) == asset["blob"]:
            continue
        if asset["path"] in held:
            raise RuntimeError(f"{BACKUP} holds another file at {asset['path']}")
        archive.register(dandiset=BACKUP, blob=asset["blob"], metadata=asset["metadata"])
        added += 1
    backed = {asset["path"]: (asset["blob"], asset["size"]) for asset in archive.list_assets(BACKUP, glob="*.avi")}
    missing = [asset["path"] for asset in originals if backed.get(asset["path"]) != (asset["blob"], asset["size"])]
    size = sum(asset["size"] for asset in originals)
    print(f"{len(originals)} original videos ({size / 1e12:.3f} TB) in {SOURCE}; registered {added} in {BACKUP}")
    print(
        f"{len(originals) - len(missing)} are now held by {BACKUP} with the same blob and size; {len(missing)} are not"
    )
    if missing:
        raise SystemExit("Not backed up: " + ", ".join(missing[:5]))


if __name__ == "__main__":
    main()
