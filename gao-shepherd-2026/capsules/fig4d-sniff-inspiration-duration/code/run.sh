#!/bin/bash
# Food-sniff inspirations are shorter than other inspirations during food handling
#
# gao-shepherd-2026/code/run_capsule.py executes this from the repository root, inside `datalad run`, wrapped in duct (see
# gao-shepherd-2026/README.md). It reads only the assets that sourcedata/dandiset-000463_assets.tsv pins, which
# code/claim.py downloads into a cache outside the repository and checks against their SHA-256.

set -euo pipefail

capsule="gao-shepherd-2026/capsules/fig4d-sniff-inspiration-duration"

export MPLBACKEND=Agg
export PYTHONPATH="gao-shepherd-2026/code"
# Start from an empty derivatives/, so that nothing an earlier run wrote survives.
rm -rf "$capsule/derivatives"
python "$capsule/code/claim.py" \
    --manifest "$capsule/sourcedata/dandiset-000463_assets.tsv" --out "$capsule/derivatives"
