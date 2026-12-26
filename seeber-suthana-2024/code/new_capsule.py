"""
Start a capsule: its ``dataset_description.json`` and ``code/run.sh``.

    python seeber-suthana-2024/code/new_capsule.py fig3e-consistency-across-sites \\
        --title "Channels with consistent theta dynamics in real-world navigation have them in imagined navigation" \\
        --description "The correlation over the 18 channels of ..." --assets "sub-*/*.nwb"

Then write ``code/claim.py``, pin the assets with ``pin_assets.py`` and run the capsule with ``run_capsule.py``.

Taken from ``gao-shepherd-2026/code/new_capsule.py``. The paper, the Dandiset and the sources every capsule shares
come from the project's ``project.json``.
"""

import argparse
import json

import stamped.project

RUN = """#!/bin/bash
# {title}
#
# {project}/code/run_capsule.py executes this from the repository root, inside `datalad run`, wrapped in duct (see
# {project}/README.md). It reads only the assets that sourcedata/dandiset-{dandiset}_assets.tsv pins, which
# code/claim.py downloads into a cache outside the repository and checks against their SHA-256.

set -euo pipefail

capsule="{project}/capsules/{name}"

export MPLBACKEND=Agg
export PYTHONPATH="{project}/code"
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

    project = stamped.project.read()
    name, dandiset = project["name"], project["dandiset"]
    capsule = stamped.project.CAPSULES / arguments.name
    relative = f"{name}/capsules/{arguments.name}"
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
                "Name": project["package"],
                "Description": project["package_description"],
                "CodeURL": f"{name}/code/{project['package']}",
            },
            {
                "Name": "stamped",
                "Description": "The pinning and fetching of Dandiset assets and the writing of claims.",
                "CodeURL": f"{name}/code/stamped",
            },
        ],
        "SourceDatasets": [
            {
                "URL": f"{dandiset['archive']}/dandiset/{dandiset['identifier']}/{dandiset['version']}",
                "Version": dandiset["version"],
                "Path": f"sourcedata/dandiset-{dandiset['identifier']}_assets.tsv",
                "Description": "The assets this capsule reads, each pinned by its asset ID and the SHA-256 of its content, since a draft Dandiset has no version of its own to pin.",
            },
            *project["sources"],
        ],
        "ReferencesAndLinks": [f"https://doi.org/{project['paper']['doi']}"],
        "Capsule": {
            "command": f"bash {relative}/code/run.sh",
            "dandiset": dandiset["identifier"],
            "assets": arguments.assets,
            "inputs": [
                f"{relative}/code",
                f"{relative}/sourcedata",
                f"{name}/code/{project['package']}",
                f"{name}/code/stamped",
                f"{name}/project.json",
                *project["inputs"],
            ],
            "outputs": [f"{relative}/derivatives"],
            "environment": f"{name}/requirements.txt",
        },
    }
    (capsule / "dataset_description.json").write_text(json.dumps(description, indent=2) + "\n")
    script = capsule / "code" / "run.sh"
    script.write_text(
        RUN.format(title=arguments.title, name=arguments.name, project=name, dandiset=dandiset["identifier"])
    )
    script.chmod(0o755)
    print(f"Started {relative}")


if __name__ == "__main__":
    main()
