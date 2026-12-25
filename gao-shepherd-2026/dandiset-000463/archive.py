"""Calls to the EMBER-DANDI API that the scripts of this directory share."""

import json
import os
import urllib.error
import urllib.request

API = "https://api-dandi.emberarchive.org/api"
KEY_VARIABLE = "EMBER_DANDI_API_KEY"
SERVER_FIELDS = ("id", "identifier", "contentUrl", "@context")


def call(method: str, url: str, /, *, body: dict | None = None) -> dict | list | None:
    """One JSON request, with the key of ``EMBER_DANDI_API_KEY`` when that is set."""
    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    if os.environ.get(KEY_VARIABLE):
        headers["Authorization"] = f"token {os.environ[KEY_VARIABLE]}"
    data = json.dumps(body).encode() if body is not None else None
    request = urllib.request.Request(url, method=method, data=data, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=300) as response:
            content = response.read()
    except urllib.error.HTTPError as error:
        raise RuntimeError(f"{method} {url}: {error.code} {error.read().decode()[:500]}") from error
    answer = json.loads(content) if content else None
    return answer


def list_assets(dandiset: str, /, *, glob: str | None = None, metadata: bool = False) -> list[dict]:
    """Every asset of the draft of a Dandiset, optionally with its metadata."""
    url = f"{API}/dandisets/{dandiset}/versions/draft/assets/?page_size=1000&order=path"
    url += f"&glob={glob}" if glob else ""
    url += "&metadata=true" if metadata else ""
    assets = []
    while url:
        page = call("GET", url)
        assets.extend(page["results"])
        url = page.get("next")
    return assets


def register(*, dandiset: str, blob: str, metadata: dict) -> dict:
    """A new asset of the draft that holds an existing blob, which moves no data."""
    kept = {key: value for key, value in metadata.items() if key not in SERVER_FIELDS}
    asset = call("POST", f"{API}/dandisets/{dandiset}/versions/draft/assets/", body={"metadata": kept, "blob_id": blob})
    return asset
