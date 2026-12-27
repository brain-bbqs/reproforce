"""
Run capsules of this directory under DataLad and duct, and record their logs.

A capsule's ``dataset_description.json`` names, under ``Capsule``, the command to run, its inputs and its outputs
(see the project's ``README.md``). Run from the repository root, with the environment of the project's
``requirements.txt`` active and DataLad, git-annex and duct on the ``PATH``:

    python seeber-suthana-2024/code/run_capsule.py fig3e-consistency-across-sites
    python seeber-suthana-2024/code/run_capsule.py --all

For each capsule the script:

1. refuses to run unless the capsule's manifest of Dandiset assets exists;
2. runs the command with ``datalad run --explicit``, which saves the outputs in a commit whose message records the
   command, inputs and outputs, so that ``datalad rerun`` can repeat it. ``duct`` wraps the whole of it and writes
   its records of time, memory and output to the capsule's ``logs/``;
3. writes ``logs/run.json``, which repeats the run record outside the commit message, since squash-merging a pull
   request rewrites commit messages, and ``logs/environment.json``, the versions of everything that ran.

After the last capsule it saves every ``logs/`` it wrote in one further commit. ``--trailer`` appends a line, such
as a ``Co-Authored-By`` trailer, to every commit message.

Taken from ``gao-shepherd-2026/code/run_capsule.py``. It finds the project and its capsules from where this file
lies, and so runs the capsules of whichever project directory holds it.
"""

import argparse
import datetime
import importlib.metadata
import json
import os
import pathlib
import platform
import re
import shutil
import subprocess
import sys

PROJECT = pathlib.Path(__file__).resolve().parent.parent
REPOSITORY = PROJECT.parent
CAPSULES = PROJECT / "capsules"
RUN_RECORD = re.compile(
    r"=== Do not change lines below ===\n(?P<record>.*)\n\^\^\^ Do not change lines above \^\^\^",
    re.DOTALL,
)
GITHUB_VARIABLES = (
    "GITHUB_REPOSITORY",
    "GITHUB_RUN_ID",
    "GITHUB_RUN_ATTEMPT",
    "GITHUB_WORKFLOW",
    "GITHUB_SHA",
    "RUNNER_OS",
    "RUNNER_ARCH",
)


def git(*arguments: str) -> str:
    output = subprocess.run(
        ["git", *arguments], cwd=REPOSITORY, check=True, capture_output=True, text=True
    ).stdout.strip()
    return output


def tool_version(command: list[str], /) -> str | None:
    if shutil.which(command[0]) is None:
        return None
    result = subprocess.run(command, capture_output=True, text=True)
    version = (result.stdout or result.stderr).strip().splitlines()[0]
    return version


def environment() -> dict:
    """The interpreter, packages and tools of this run."""
    distributions = {
        distribution.metadata["Name"]: distribution.version for distribution in importlib.metadata.distributions()
    }
    record = {
        "python": platform.python_version(),
        "python_executable_prefix": sys.prefix.replace(str(pathlib.Path.home()), "~"),
        "platform": platform.platform(),
        "tools": {
            "git": tool_version(["git", "--version"]),
            "git-annex": tool_version(["git", "annex", "version", "--raw"]),
            "datalad": tool_version(["datalad", "--version"]),
            "duct": tool_version(["duct", "--version"]),
        },
        "packages": dict(sorted(distributions.items(), key=lambda item: item[0].lower())),
    }
    return record


def amend_with_trailers(trailers: list[str], /) -> None:
    if not trailers:
        return
    message = git("log", "-1", "--format=%B")
    subprocess.run(
        ["git", "commit", "--amend", "--no-verify", "--quiet", "--message", message + "\n\n" + "\n".join(trailers)],
        cwd=REPOSITORY,
        check=True,
    )


def run(name: str, /, *, trailers: list[str]) -> int:
    capsule = CAPSULES / name
    relative = capsule.relative_to(REPOSITORY)
    description = json.loads((capsule / "dataset_description.json").read_text())
    specification = description["Capsule"]
    manifest = capsule / "sourcedata" / f"dandiset-{specification['dandiset']}_assets.tsv"
    if not manifest.exists():
        sys.exit(
            f"{manifest.relative_to(REPOSITORY)} is missing; run `python {PROJECT.name}/code/pin_assets.py {name}`"
        )

    logs = capsule / "logs"
    logs.mkdir(exist_ok=True)
    message = f"{name}: {description['Name']}"
    command = [
        "duct",
        "--output-prefix",
        f"{relative}/logs/duct_",
        "--clobber",
        "--fail-time",
        "0",
        "--message",
        message,
        "datalad",
        "run",
        "--explicit",
        "--message",
        message,
        *[argument for path in specification["inputs"] for argument in ("--input", path)],
        *[argument for path in specification["outputs"] for argument in ("--output", path)],
        specification["command"],
    ]
    parent = git("rev-parse", "HEAD")
    started_at = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
    result = subprocess.run(command, cwd=REPOSITORY)
    finished_at = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")

    head = git("rev-parse", "HEAD")
    record = {
        "capsule": name,
        "exit_code": result.returncode,
        "started_at": started_at,
        "finished_at": finished_at,
        "parent_commit": parent,
        "commit": None,
        "datalad_run_record": None,
        "rerun": None,
        "github_actions": {name: os.environ[name] for name in GITHUB_VARIABLES if name in os.environ} or None,
    }
    if result.returncode == 0 and head != parent:
        amend_with_trailers(trailers)
        head = git("rev-parse", "HEAD")
        match = RUN_RECORD.search(git("log", "-1", "--format=%B"))
        record["commit"] = head
        record["datalad_run_record"] = json.loads(match["record"]) if match else None
        record["rerun"] = f"datalad rerun {head}"
    (logs / "run.json").write_text(json.dumps(record, indent=2) + "\n")
    (logs / "environment.json").write_text(json.dumps(environment(), indent=2) + "\n")
    return result.returncode


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("capsules", nargs="*", help="Names of capsule directories under capsules/")
    parser.add_argument("--all", action="store_true", help="Run every capsule")
    parser.add_argument("--trailer", action="append", default=[], help="Line to append to every commit message")
    arguments = parser.parse_args()
    names = sorted(path.name for path in CAPSULES.iterdir() if path.is_dir()) if arguments.all else arguments.capsules

    failed = [name for name in names if run(name, trailers=arguments.trailer) != 0]
    save_message = "Recorded the logs of " + ", ".join(names)
    if arguments.trailer:
        save_message += "\n\n" + "\n".join(arguments.trailer)
    subprocess.run(
        ["datalad", "save", "--message", save_message, *[f"{PROJECT.name}/capsules/{name}/logs" for name in names]],
        cwd=REPOSITORY,
        check=True,
    )
    if failed:
        sys.exit("Failed: " + ", ".join(failed))


if __name__ == "__main__":
    main()
