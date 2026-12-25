"""Pin the assets of a Dandiset that a capsule reads, and fetch them by content.

A capsule holds ``sourcedata/dandiset-{id}_assets.tsv``, one row per asset with the identifiers the archive gave it
and the SHA-256 of its content. ``fetch`` downloads each asset once into a cache named by that digest, checks the
digest, and links it into the capsule at its path in the Dandiset. A draft Dandiset can change, so the digest is
what makes a rerun read the same bytes, or fail.
"""

import csv
import hashlib
import json
import os
import pathlib
import urllib.request

ARCHIVE_API = "https://api-dandi.emberarchive.org/api"
COLUMNS = ("path", "asset_id", "blob", "size", "sha256", "dandi_etag", "url")
CACHE_VARIABLE = "REPROFORCE_CACHE"
CHUNK = 1 << 20


def cache_directory() -> pathlib.Path:
    default = pathlib.Path.home() / ".cache" / "reproforce"
    directory = pathlib.Path(os.environ.get(CACHE_VARIABLE, default)) / "sha256"
    return directory


def list_assets(*, dandiset: str, version: str = "draft", glob: str = "*.nwb") -> list[dict]:
    """Every asset of the version that matches ``glob``, with the digests the archive holds for it."""
    url = f"{ARCHIVE_API}/dandisets/{dandiset}/versions/{version}/assets/?page_size=1000&order=path&metadata=true&glob={glob}"
    rows = []
    while url:
        with urllib.request.urlopen(url, timeout=300) as response:
            page = json.load(response)
        for asset in page["results"]:
            metadata = asset["metadata"]
            store = [link for link in metadata["contentUrl"] if "/blobs/" in link]
            rows.append(
                {
                    "path": asset["path"],
                    "asset_id": asset["asset_id"],
                    "blob": asset["blob"],
                    "size": asset["size"],
                    "sha256": metadata["digest"]["dandi:sha2-256"],
                    "dandi_etag": metadata["digest"]["dandi:dandi-etag"],
                    "url": store[0] if store else metadata["contentUrl"][0],
                }
            )
        url = page.get("next")
    return rows


def write_manifest(rows: list[dict], /, *, path: pathlib.Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=COLUMNS, delimiter="\t", lineterminator="\n")
        writer.writeheader()
        for row in sorted(rows, key=lambda row: row["path"]):
            writer.writerow({column: row[column] for column in COLUMNS})


def read_manifest(path: pathlib.Path, /) -> list[dict]:
    with path.open(newline="") as file:
        rows = list(csv.DictReader(file, delimiter="\t"))
    for row in rows:
        row["size"] = int(row["size"])
    return rows


def sha256_of(path: pathlib.Path, /) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        while chunk := file.read(CHUNK):
            digest.update(chunk)
    return digest.hexdigest()


def fetch_asset(row: dict, /) -> pathlib.Path:
    """The cached file for one manifest row, downloaded and verified if the cache does not hold it yet."""
    target = cache_directory() / row["sha256"]
    if target.exists():
        return target
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_suffix(".part")
    digest = hashlib.sha256()
    with urllib.request.urlopen(row["url"], timeout=600) as response, partial.open("wb") as file:
        while chunk := response.read(CHUNK):
            digest.update(chunk)
            file.write(chunk)
    if digest.hexdigest() != row["sha256"]:
        partial.unlink()
        raise ValueError(f"{row['path']}: the content at {row['url']} no longer has SHA-256 {row['sha256']}")
    partial.replace(target)
    return target


def fetch(manifest: pathlib.Path, /) -> dict[str, pathlib.Path]:
    """Every asset of the manifest, as a mapping from its path in the Dandiset to its verified local file."""
    files = {row["path"]: fetch_asset(row) for row in read_manifest(manifest)}
    return files
