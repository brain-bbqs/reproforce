"""
Start a capsule: its ``dataset_description.json`` and ``code/run.sh``.

    python gao-shepherd-2026/code/new_capsule.py fig1k-latency-median \\
        --title "Food sniffs follow the start of an inspiration by milliseconds" \\
        --description "The median time from ..." --assets "sub-msn*/*.nwb"

Then write ``code/claim.py``, pin the assets with ``pin_assets.py`` and run the capsule with ``run_capsule.py``.
"""

import argparse
import json
import pathlib

PROJECT = pathlib.Path(__file__).resolve().parent.parent
CAPSULES = PROJECT / "capsules"
DANDISET = "000463"
RUN = """#!/bin/bash
# {title}
#
# gao-shepherd-2026/code/run_capsule.py executes this from the repository root, inside `datalad run`, wrapped in duct (see
# gao-shepherd-2026/README.md). It reads only the assets that sourcedata/dandiset-{dandiset}_assets.tsv pins, which
# code/claim.py downloads into a cache outside the repository and checks against their SHA-256.

set -euo pipefail

capsule="gao-shepherd-2026/capsules/{name}"

export MPLBACKEND=Agg
export PYTHONPATH="gao-shepherd-2026/code"
# Start from an empty derivatives/, so that nothing an earlier run wrote survives.
rm -rf "$capsule/derivatives"
python "$capsule/code/claim.py" \\
    --manifest "$capsule/sourcedata/dandiset-{dandiset}_assets.tsv" --out "$capsule/derivatives"
"""


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("name", help="The capsule's directory name: lowercase letters, digits and hyphens")
    parser.add_argument("--title", required=True, help="One line saying what the capsule tests")
    parser.add_argument("--description", required=True, help="What the capsule computes, and from what")
    parser.add_argument("--assets", nargs="+", required=True, help="Glob patterns of the Dandiset assets it reads")
    arguments = parser.parse_args()

    capsule = CAPSULES / arguments.name
    relative = f"gao-shepherd-2026/capsules/{arguments.name}"
    (capsule / "code").mkdir(parents=True, exist_ok=True)
    description = {
        "Name": arguments.title,
        "Description": arguments.description,
        "BIDSVersion": "1.10.1",
        "DatasetType": "study",
        "License": "CC-BY-4.0",
        "GeneratedBy": [
            {
                "Name": "claim.py",
                "Description": "The analysis of this capsule and the claims it writes.",
                "CodeURL": f"{relative}/code/claim.py",
            },
            {
                "Name": "foodsniff",
                "Description": "The reading of the NWB files and the detection of breaths and food sniffs, shared by the capsules.",
                "CodeURL": "gao-shepherd-2026/code/foodsniff",
            },
        ],
        "SourceDatasets": [
            {
                "URL": f"https://dandi.emberarchive.org/dandiset/{DANDISET}/draft",
                "Version": "draft",
                "Path": f"sourcedata/dandiset-{DANDISET}_assets.tsv",
                "Description": "The assets this capsule reads, each pinned by its asset ID and the SHA-256 of its content, since a draft Dandiset has no version of its own to pin.",
            },
            {
                "URL": "https://doi.org/10.5281/zenodo.18634310",
                "Version": "md5:2e1ca76b555e30e2e76d00271ae68072 (source_data.zip)",
                "Path": "../../annotations",
                "Description": "The authors' deposit of code and source data. The capsule reads the food-handling windows and event tables that code/extract_annotations.py took from it, which the Dandiset does not hold.",
            },
        ],
        "ReferencesAndLinks": ["https://doi.org/10.1126/sciadv.aed3610"],
        "Capsule": {
            "command": f"bash {relative}/code/run.sh",
            "dandiset": DANDISET,
            "assets": arguments.assets,
            "inputs": [
                f"{relative}/code",
                f"{relative}/sourcedata",
                "gao-shepherd-2026/code/foodsniff",
                "gao-shepherd-2026/annotations",
            ],
            "outputs": [f"{relative}/derivatives"],
            "environment": "gao-shepherd-2026/requirements.txt",
        },
    }
    (capsule / "dataset_description.json").write_text(json.dumps(description, indent=2) + "\n")
    script = capsule / "code" / "run.sh"
    script.write_text(RUN.format(title=arguments.title, name=arguments.name, dandiset=DANDISET))
    script.chmod(0o755)
    print(f"Started {relative}")


if __name__ == "__main__":
    main()
