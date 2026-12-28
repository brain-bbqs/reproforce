"""Edit NWB assets of EMBER Dandiset 000463 in place: download, change the file, and replace the asset."""

import json
import pathlib
from collections.abc import Callable

import archive
import dandi.dandiapi
import reencode_videos

DANDISET = "000463"
ATTEMPTS = 3


def download(asset: dict, /, *, directory: pathlib.Path) -> pathlib.Path:
    """One asset, checked against its SHA-256, tried again when a transfer is cut short or fails."""
    for attempt in range(1, ATTEMPTS + 1):
        try:
            return reencode_videos.download(asset, directory=directory)
        except (RuntimeError, OSError):
            if attempt == ATTEMPTS:
                raise
    raise AssertionError("unreachable")


def edit_assets(paths: list[str], /, *, work: pathlib.Path, edit: Callable[..., dict], label: str) -> None:
    """Let ``edit`` change each NWB asset named, or every one when none is named, and replace those it changed.

    ``edit`` takes the downloaded file and, as ``path``, the asset's path in the Dandiset. It changes the file in
    place and returns what it changed, or nothing when the file needed no change, in which case the asset is left
    as it is. One line of JSON is printed per asset, with what
    ``edit`` returned under ``label``. Replacing an asset needs the ``dandi`` package and an owner's API key in
    ``EMBER_DANDI_API_KEY``.
    """
    work.mkdir(parents=True, exist_ok=True)
    assets = archive.list_assets(DANDISET, glob="*.nwb", metadata=True)
    unknown = sorted(set(paths) - {asset["path"] for asset in assets})
    if unknown:
        raise SystemExit("Not in the Dandiset: " + ", ".join(unknown))
    assets = [asset for asset in assets if not paths or asset["path"] in paths]
    with dandi.dandiapi.DandiAPIClient(api_url=archive.API) as client:
        client.dandi_authenticate()
        dandiset = client.get_dandiset(DANDISET, "draft")
        for asset in assets:
            local = download(asset, directory=work)
            record = {"nwb": asset["path"], label: edit(local, path=asset["path"]), "replaced": False}
            if record[label]:
                dandiset.upload_raw_asset(
                    local,
                    reencode_videos.nwb_metadata(asset["metadata"]),
                    replace_asset=dandiset.get_asset(asset["asset_id"]),
                )
                record.update(
                    {
                        "replaced": True,
                        "nwb_bytes": local.stat().st_size,
                        "nwb_sha256": reencode_videos.sha256_of(local),
                    }
                )
            local.unlink()
            print(json.dumps(record), flush=True)
