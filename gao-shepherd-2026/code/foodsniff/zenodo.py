"""Read the source data the authors deposited with their code (Zenodo 10.5281/zenodo.18634310, CC-BY-4.0).

The deposit holds pickles. ``load`` unpickles them with an unpickler that resolves only the names numpy and pandas
need to rebuild arrays and tables, and refuses every other, so that reading the deposit cannot run its code.
"""

import hashlib
import importlib
import pickle
import urllib.request
import zipfile

import pandas

from . import dandiset

RECORD = "18634310"
DOI = "10.5281/zenodo.18634310"
ARCHIVE = "source_data.zip"
ARCHIVE_URL = f"https://zenodo.org/api/records/{RECORD}/files/{ARCHIVE}/content"
ARCHIVE_MD5 = "2e1ca76b555e30e2e76d00271ae68072"
BUILTINS = {"slice", "set", "frozenset", "list", "dict", "tuple", "range", "complex", "bytearray"}


class Unpickler(pickle.Unpickler):
    def find_class(self, module: str, name: str):
        root = module.split(".")[0]
        if root == "builtins" and name in BUILTINS:
            return getattr(importlib.import_module(module), name)
        if root not in ("numpy", "pandas"):
            raise pickle.UnpicklingError(f"refused to load {module}.{name}")
        if module == "pandas.core.indexes.numeric":
            return pandas.Index
        if module.startswith("numpy.core"):
            module = module.replace("numpy.core", "numpy._core", 1)
        return getattr(importlib.import_module(module), name)


def fetch_archive() -> zipfile.ZipFile:
    """The deposit's ``source_data.zip``, downloaded once into the cache and checked against its MD5."""
    target = dandiset.cache_directory().parent / "zenodo" / RECORD / ARCHIVE
    if not target.exists():
        target.parent.mkdir(parents=True, exist_ok=True)
        partial = target.with_suffix(".part")
        digest = hashlib.md5()
        with urllib.request.urlopen(ARCHIVE_URL, timeout=1800) as response, partial.open("wb") as file:
            while chunk := response.read(dandiset.CHUNK):
                digest.update(chunk)
                file.write(chunk)
        if digest.hexdigest() != ARCHIVE_MD5:
            partial.unlink()
            raise ValueError(f"{ARCHIVE} of Zenodo record {RECORD} no longer has MD5 {ARCHIVE_MD5}")
        partial.replace(target)
    archive = zipfile.ZipFile(target)
    return archive


def load(archive: zipfile.ZipFile, /, *, member: str):
    with archive.open(member) as file:
        loaded = Unpickler(file).load()
    return loaded
