"""
Run ``reencode_videos.py --replace`` over every session of EMBER Dandiset 000463 that still has video segments.

Which sessions remain is read from the archive, so the script can be stopped and run again. Each session runs
in a process of its own, ``--workers`` at a time, and its record, or its error, is appended to ``--log`` as one
line of JSON. With ``--minutes``, no session is started after that long, so that a run can be given a time limit
without a session being cut off part way. ``--gigabytes`` leaves the sessions with more video than that for a run
with fewer workers, since every worker needs room for a whole session. Run from the repository root:

    python gao-shepherd-2026/code/dandiset-000463/reencode_all.py --work /scratch/videos --log /scratch/reencode.jsonl
"""

import argparse
import concurrent.futures
import json
import pathlib
import subprocess
import sys
import threading
import time

import archive

HERE = pathlib.Path(__file__).resolve().parent
DANDISET = "000463"


def remaining(*, gigabytes: float | None = None) -> list[str]:
    """The folders of 000463 that still hold AVI segments, largest sessions last, none above ``gigabytes``."""
    sizes: dict[str, int] = {}
    for asset in archive.list_assets(DANDISET, glob="*.avi"):
        folder = str(pathlib.PurePosixPath(asset["path"]).parent)
        sizes[folder] = sizes.get(folder, 0) + asset["size"]
    folders = sorted(sizes, key=lambda folder: (sizes[folder], folder))
    return [folder for folder in folders if gigabytes is None or sizes[folder] <= gigabytes * 1e9]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--work", type=pathlib.Path, required=True, help="A directory with room for the segments")
    parser.add_argument("--log", type=pathlib.Path, required=True, help="Where to append one line of JSON a session")
    parser.add_argument("--workers", type=int, default=2, help="Sessions to run at a time")
    parser.add_argument("--minutes", type=float, default=None, help="Start no session after this many minutes")
    parser.add_argument("--gigabytes", type=float, default=None, help="Leave sessions with more video than this")
    arguments = parser.parse_args()

    folders = remaining(gigabytes=arguments.gigabytes)
    deadline = time.monotonic() + 60 * arguments.minutes if arguments.minutes else None
    lock = threading.Lock()
    print(f"{len(folders)} sessions to run", flush=True)

    def run(folder: str, /) -> str:
        if deadline and time.monotonic() > deadline:
            return "not started"
        started = time.monotonic()
        command = [sys.executable, str(HERE / "reencode_videos.py"), folder, "--work", str(arguments.work), "--replace"]
        result = subprocess.run(command, capture_output=True, text=True)
        if result.returncode == 0:
            record = json.loads(result.stdout.strip().splitlines()[-1])
        else:
            record = {"session": folder, "replaced": False, "error": (result.stderr or result.stdout).strip()[-600:]}
        record["seconds"] = round(time.monotonic() - started, 1)
        with lock, arguments.log.open("a") as file:
            file.write(json.dumps(record) + "\n")
        outcome = "replaced" if record.get("replaced") else "failed"
        print(f"{outcome} {folder} in {record['seconds']} s", flush=True)
        return outcome

    with concurrent.futures.ThreadPoolExecutor(max_workers=arguments.workers) as pool:
        outcomes = list(pool.map(run, folders))
    counts = {outcome: outcomes.count(outcome) for outcome in sorted(set(outcomes))}
    print(f"this run: {counts}; {len(remaining())} sessions still have video segments", flush=True)


if __name__ == "__main__":
    main()
