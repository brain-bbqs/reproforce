#!/bin/bash
# Channels with consistent theta dynamics in real-world navigation have them in imagined navigation
#
# seeber-suthana-2024/code/run_capsule.py executes this from the repository root, inside `datalad run`, wrapped in duct (see
# seeber-suthana-2024/README.md). It reads only the assets that sourcedata/dandiset-000479_assets.tsv pins, which
# code/claim.py downloads into a cache outside the repository and checks against their SHA-256.

set -euo pipefail

capsule="seeber-suthana-2024/capsules/fig3e-consistency-across-sites"

export MPLBACKEND=Agg
export PYTHONPATH="seeber-suthana-2024/code"
# Start from an empty derivatives/, so that nothing an earlier run wrote survives.
rm -rf "$capsule/derivatives"
python "$capsule/code/claim.py" \
    --manifest "$capsule/sourcedata/dandiset-000479_assets.tsv" --out "$capsule/derivatives"
