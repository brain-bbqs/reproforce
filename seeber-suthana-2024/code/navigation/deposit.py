"""Read the MATLAB files of the authors' deposit (Zenodo 10.5281/zenodo.13743052).

The deposit is licensed CC-BY-NC-ND-4.0, and its files are not copied into this repository. ``fetch`` downloads its
one archive into the cache outside the repository, checks it against the MD5 Zenodo records, and ``arrays`` reads
the four MAT files from it. They are MATLAB 5 files of numeric arrays, which ``scipy.io.loadmat`` reads without
running any code.
"""

import hashlib
import io
import urllib.request
import zipfile

import numpy
import scipy.io

import stamped.dandiset

RECORD = "13743052"
DOI = "10.5281/zenodo.13743052"
ARCHIVE = "Seeber_etal_2024_data_code.zip"
ARCHIVE_URL = f"https://zenodo.org/api/records/{RECORD}/files/{ARCHIVE}/content"
ARCHIVE_MD5 = "fe4b22e895a729a26c009d1992dc257e"
FILES = ("data_1.mat", "data_2.mat", "data_3.mat", "data_4.mat")


def fetch() -> zipfile.ZipFile:
    """The deposit's archive, downloaded once into the cache and checked against its MD5."""
    target = stamped.dandiset.cache_directory().parent / "zenodo" / RECORD / ARCHIVE
    if not target.exists():
        target.parent.mkdir(parents=True, exist_ok=True)
        partial = target.with_suffix(".part")
        digest = hashlib.md5()
        with urllib.request.urlopen(ARCHIVE_URL, timeout=1800) as response, partial.open("wb") as file:
            while chunk := response.read(stamped.dandiset.CHUNK):
                digest.update(chunk)
                file.write(chunk)
        if digest.hexdigest() != ARCHIVE_MD5:
            partial.unlink()
            raise ValueError(f"{ARCHIVE} of Zenodo record {RECORD} no longer has MD5 {ARCHIVE_MD5}")
        partial.replace(target)
    archive = zipfile.ZipFile(target)
    return archive


def arrays(archive: zipfile.ZipFile, /) -> dict[str, dict[str, numpy.ndarray]]:
    """Every variable of the four MAT files, by file name and variable name."""
    members = {name.rsplit("/", 1)[-1]: name for name in archive.namelist()}
    loaded = {}
    for name in FILES:
        content = scipy.io.loadmat(io.BytesIO(archive.read(members[name])))
        loaded[name] = {key: value for key, value in content.items() if not key.startswith("__")}
    return loaded
