"""The project a capsule belongs to: its paper, its Dandiset and where it lives in the repository.

``project.json`` at the root of a project directory holds what differs between projects, so that the modules of
this package and the four scripts beside it (``new_capsule.py``, ``pin_assets.py``, ``run_capsule.py``,
``summarize.py``) hold nothing that is specific to one paper.
"""

import json
import pathlib

PROJECT = pathlib.Path(__file__).resolve().parent.parent.parent
REPOSITORY = PROJECT.parent
CAPSULES = PROJECT / "capsules"


def read() -> dict:
    project = json.loads((PROJECT / "project.json").read_text())
    return project


def relative(path: pathlib.Path, /) -> str:
    """A path as the repository names it, with forward slashes."""
    name = path.resolve().relative_to(REPOSITORY).as_posix()
    return name
