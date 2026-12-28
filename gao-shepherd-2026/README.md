# Shepherd lab: "Dexterous single sniffs for ethological active olfaction"

A reproduction of the claims of [Gao et al., Sci. Adv. 12, eaed3610 (2026)](https://doi.org/10.1126/sciadv.aed3610) from the NWB files of [EMBER Dandiset 000463](https://dandi.emberarchive.org/dandiset/000463/draft).

Every claim is tested in a **capsule** of its own, so that each claim, the data it rests on and the run that tested it can enter a knowledge graph as one unit.
[`claims.md`](claims.md) lists every claim with what the paper reports, what the capsule found, and the outcome.

The capsules run the authors' published detection code, ported to read NWB, on the Dandiset's files.
That code and the hand-set food-handling window of each video come from the authors' deposit, [Zenodo 10.5281/zenodo.18634310](https://doi.org/10.5281/zenodo.18634310).
The Dandiset holds neither, so each capsule names both as its sources.

Three findings stand above the single claims:

- **The Dandiset holds the data the paper analysed.** For 325 of the 344 food sniffs of Fig. 1, the hand-nose distance the authors saved equals the one the Dandiset's pose estimation gives, and the published breath detection regenerates 337 of their 344 inspiration starts to the sample.
- **The authors' own table reproduces the paper.** The numbers of Fig. 1K follow exactly from the table in the deposit.
- **The published code does not regenerate that table's food sniffs.** With the parameters of the deposit's example notebook it finds 131 of the 344, and others in their place. The deposit does not record the parameters or curation of the other videos.

The capsule [`fig1k-deposit-agreement`](capsules/fig1k-deposit-agreement/) holds these three.

## Layout

```
gao-shepherd-2026/
├── claims.md, claims.tsv   ← every claim and its outcome, written by code/summarize.py
├── untested_claims.tsv     ← the paper's claims the Dandiset cannot test, each with what is missing
├── requirements.txt        ← the environment the capsules run in, pinned exactly
├── code/                   ← all the code of the study
│   ├── foodsniff/          ← reads the NWB files, detects breaths and food sniffs, writes claims
│   ├── new_capsule.py      ← starts a capsule
│   ├── pin_assets.py       ← pins the Dandiset assets a capsule reads
│   ├── run_capsule.py      ← runs capsules under DataLad and duct
│   ├── summarize.py        ← writes claims.md and claims.tsv
│   ├── extract_annotations.py  ← takes the tables of annotations/ from the authors' Zenodo deposit
│   └── dandiset-000463/    ← every script that changed the Dandiset in the archive, and every check of it
├── capsules/{claim}/       ← one BIDS study dataset per claim, see below
├── annotations/            ← the food-handling windows and event tables of the authors' Zenodo deposit
└── dandiset-000463/        ← the review of the Dandiset's packaging, what was changed in the archive, and the tables that record it
```

Code lives under `code/` only, and under the `code/` of each capsule.
The other directories hold what the code reads and writes.

## A capsule

The layout follows the job capsules of [DANDI Compute](https://github.com/dandi-compute/dandi-compute-core) and [DANDI Validations](https://github.com/dandi-validations/dandi-validations), and the capsules of the NWB Benchmarks manuscript.

```
capsules/{claim}/
├── dataset_description.json  ← a BIDS study dataset: what the capsule tests, its code, its source, and under
│                                "Capsule" the command, inputs and outputs that run_capsule.py runs
├── code/        ← run.sh, the command datalad run executes, and claim.py, the analysis
├── sourcedata/  ← dandiset-000463_assets.tsv: the assets the capsule reads, each pinned by asset ID and SHA-256
├── logs/        ← duct_info.json, duct_usage.jsonl, duct_stdout, duct_stderr: duct's records of the run;
│                  run.json: the DataLad run record and the commit it made; environment.json: every version
└── derivatives/ ← claims.json, claims.jsonld, and the tables behind them
```

`derivatives/claims.json` holds one entry per number or test behind the capsule's statement:

- `statement` and `location`: what the paper says, and where.
- `reported`: the value the paper gives.
- `value`, `text` and `unit`, or `test` and `supported`: what this capsule computed.
- `agreement`: the criterion that compares the two, fixed in `claim.py` before the run, and its `outcome`.
- `evidence`: how the value was computed, and what the Dandiset did not say.

An outcome is one of:

- **reproduced**: the value agrees within the stated tolerance, or the test supports the statement.
- **qualitatively reproduced**: the direction and conclusion hold, the number does not.
- **not reproduced**: neither holds with this reimplementation.
- **not testable**: the Dandiset lacks what the claim needs (`untested_claims.tsv`).

`derivatives/claims.jsonld` says the same in JSON-LD.
Each claim is a `schema:Claim` that appears in the paper (by DOI) and was generated by the capsule's run, a `prov:Activity` that used each Dandiset asset by its archive ID, URL and SHA-256.

## Running

The capsules need Python 3.13 with `requirements.txt`, and DataLad, git-annex and duct on the `PATH`:

```bash
uv venv --python 3.13 .venv && uv pip install --python .venv -r gao-shepherd-2026/requirements.txt
```

```bash
uv tool install datalad && uv tool install git-annex && uv tool install con-duct
```

Run from the repository root, with the environment active:

```bash
source .venv/bin/activate && python gao-shepherd-2026/code/run_capsule.py fig1k-latency-median
```

```bash
python gao-shepherd-2026/code/run_capsule.py --all && python gao-shepherd-2026/code/summarize.py
```

A run downloads the assets its manifest names into `~/.cache/reproforce` (or `$REPROFORCE_CACHE`), 6.8 GB for all capsules, and refuses an asset whose SHA-256 has changed.
`fig1k-deposit-agreement` also downloads the deposit's `source_data.zip` (1 GB), and refuses it if its MD5 has changed.
`run_capsule.py` runs `code/run.sh` with `datalad run --explicit`, wrapped in duct, which saves the outputs in one commit per capsule, and then saves the logs of all of them in one more.
Each run's commit message is DataLad's record of the run, so `datalad rerun <commit>` repeats it in any clone.
A squash merge rewrites that message, so `logs/run.json` keeps a copy of the record with the commit it was made in.

The Dandiset is a draft, so its files can be replaced.
After they are, pin the new assets and rerun:

```bash
PYTHONPATH=gao-shepherd-2026/code python gao-shepherd-2026/code/pin_assets.py --all
```

That has happened several times in December 2026: every NWB file was replaced with a corrected one, every video re-encoded, and events and derived series added ([`dandiset-000463/`](dandiset-000463/)).
The capsules are pinned to the replaced files, and wrote the same tables, figures and outcomes on them as on the originals.

## Adding a capsule

1. Start it with `python gao-shepherd-2026/code/new_capsule.py {claim} --title ... --description ... --assets "sub-msn*/*.nwb"`.
2. Write `code/claim.py`, with the paper's statement, the reported value and the agreement criterion, ending in `foodsniff.claims.write_claims`.
3. Pin its assets with `pin_assets.py`, run it with `run_capsule.py`, and run `summarize.py`.

## Where the published code differs from the paper's Methods

`foodsniff.kinematics` and `foodsniff.breathing` follow the deposit's `analysis_main_pipline_example.ipynb` and `sniff_analysis.py`.
On the deposit's example video they return the same three food sniffs, the same 188 breath extrema and the same latencies as the files the authors saved.
The code departs from the Methods in these ways, and the capsules follow the code:

- **Keypoints.** The hands are `L3b`, `L4b`, `R3b` and `R4b` of the Dandiset's pose estimation, and the nose is `N0`.
- **Likelihood.** A frame is trusted with a nose likelihood above 0.95 and a hand likelihood above 0.8, where the Methods say 0.99. The distance is interpolated over the other frames.
- **Food-handling window.** Detection runs inside a window set by hand for each video. `annotations/handling_windows.tsv` holds the 182 windows of the deposit.
- **Baseline.** Dips are measured against the distance smoothed twice with a 200-frame Hann window, where the Methods say a 2 s running mean. The amplitude is measured from the lowest 2 s running mean in the window, where the Methods say the median during food holding.
- **Time of a food sniff.** It is the frame before the minimum of the hand-nose distance, 3.3 ms earlier, which is the size of the latency the paper reports.
- **Breaths.** The amplitude threshold is 0.05 of the stored unit, where the Methods say 0.5 mV. The notch filter is designed for 10 kHz also where the recording is at 50 kHz.

Sessions without a window in the deposit are not analysed, since the amplitude rule has no meaning without one.
That leaves out the food novelty, methimazole and fecal ball experiments (`untested_claims.tsv`).

## The annotations

[`annotations/`](annotations/) holds what `code/extract_annotations.py` took from the deposit, keyed by Dandiset asset path: the food-handling windows, the photostimulation trains the authors kept, the 344 food sniffs of Fig. 1, every food sniff of the per-video event files, and the behaviours scored by eye for Fig. 4.
The deposit is CC-BY-4.0 (Gao and Barrett).
Its files are pickles, which `foodsniff.zenodo` reads with an unpickler that resolves only the names numpy and pandas need.

## How the capsules follow the STAMPED principles

| Property | How the capsules meet it | Where they stop short |
| --- | --- | --- |
| **Self-contained** | Each capsule names its code, its command and every asset it reads, with digests. | The assets are named, not held: a run downloads them. The shared `foodsniff` code and the annotations live beside the capsules, not in each. |
| **Tracked** | Inputs are pinned by SHA-256 and checked on download. DataLad records the command, inputs and outputs of every run. | The Dandiset has no published version, so the pin is per asset. |
| **Actionable** | `run_capsule.py` reruns a capsule, and `datalad rerun` repeats any recorded run. | |
| **Modular** | One claim per capsule, each with its own inputs and outputs, none reading another's. | Capsules are directories of this repository, not datasets of their own. |
| **Portable** | Commands use paths relative to the repository root, and the Python environment is pinned exactly. | The environment is a pinned package list, not a container image. |
| **Ephemeral** | A capsule runs from a fresh clone, and starts from an empty `derivatives/`. | Capsules are run by hand, not by a workflow. |
| **Distributable** | The repository and the Dandiset are public. | Neither has an archived release yet. |
