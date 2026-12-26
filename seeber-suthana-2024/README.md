# Suthana lab: "Human neural dynamics of real-world and imagined navigation"

A reproduction of the claims of [Seeber et al., Nat. Hum. Behav. 9, 781-793 (2025)](https://doi.org/10.1038/s41562-025-02119-3) from the NWB file of [EMBER Dandiset 000479](https://dandi.emberarchive.org/dandiset/000479/draft).

Every claim is tested in a **capsule** of its own, so that each claim, the data it rests on and the run that tested it can enter a knowledge graph as one unit.
[`claims.md`](claims.md) lists every claim with what the paper reports, what the capsule found, and the outcome.

The Dandiset holds no recording.
Its one file is a conversion of the authors' deposit, [Zenodo 10.5281/zenodo.13743052](https://doi.org/10.5281/zenodo.13743052): the arrays behind Figs. 1 to 4.
So a capsule here can recompute a statistic from the values of a figure, and cannot rerun the analysis that made those values.

Four findings stand above the single claims:

- **The Dandiset holds the deposit's values exactly.** 44 of the deposit's 54 arrays are in the file and equal the deposit's, bit for bit. Four more are not stored, and come out the same when they are recomputed from the file. Six are missing, none of which a number of the paper rests on (capsule [`deposit-agreement`](capsules/deposit-agreement/)).
- **The statistics of Figs. 3 and 4 follow from those values.** The capsules recompute 31 numbers, intervals and tests of Figs. 3d,e and 4d,e,g,h. 24 are reproduced: 21 come out as printed, among them the whole mixed-effects model of Fig. 3e, and three P values come within a factor of three.
- **Seven are not.** The effect sizes of Fig. 3d (1.76 and 2.72 here, 1.83 and 3.06 in the paper), its two intervals, and two of the shift tests of Fig. 4 differ, in each case where the Methods leave the computation open. The seventh is the "r = 0.67" of Fig. 3e, which is Spearman's coefficient; Pearson's, which the Methods name, is 0.60.
- **The file disagrees with the paper on the participants' ages**: 24 to 45 years in the file, 24 to 40 in the paper.

25 claims are not tested ([`untested_claims.tsv`](untested_claims.tsv)). Most need recordings, single channels or single trials. Three have no capsule yet, though the Dandiset holds at least part of what they need.
[`dandiset-000479/`](dandiset-000479/) reviews how the Dandiset is packaged, and holds corrections that are ready and not applied.

## Outcomes

| Outcome | Claims |
| --- | --- |
| reproduced | 28 |
| qualitatively reproduced | 24 |
| not reproduced | 2 |
| not testable | 25 |

The two that are not reproduced:

- The age range (above).
- [`fig2c-theta-before-turns`](capsules/fig2c-theta-before-turns/). Group mean theta is 1.1 z above the route mean in the second before turns on both routes, before 7 of 8 turns. The capsule's own test, against the same windows at every circular shift along the route, gives P = 0.03 on the right route and P = 0.06 on the left, which misses the criterion fixed before the run. The paper gives no number for this panel.

Most of the claims that are qualitatively reproduced are ones the paper states without a number, or tests over channels where the Dandiset holds only the group mean.

## Layout

```
seeber-suthana-2024/
├── claims.md, claims.tsv   ← every claim and its outcome, written by code/summarize.py
├── untested_claims.tsv     ← the paper's claims the Dandiset cannot test, each with what is missing
├── project.json            ← the paper, the Dandiset and the repository, read by the tooling
├── requirements.txt        ← the environment the capsules run in, pinned exactly
├── code/
│   ├── navigation/         ← reads the NWB file, holds the statistics and the criteria
│   ├── stamped/            ← pins and fetches Dandiset assets, writes tables and claims
│   ├── new_capsule.py      ← starts a capsule
│   ├── pin_assets.py       ← pins the Dandiset assets a capsule reads
│   ├── run_capsule.py      ← runs capsules under DataLad and duct
│   ├── summarize.py        ← writes claims.md and claims.tsv
│   └── generate-figures/, notebook/  ← the figure scripts and notebook of pull request 2
├── capsules/{claim}/       ← one BIDS study dataset per claim, see below
├── dandiset-000479/        ← the review of the Dandiset's packaging, and the corrections prepared for it
└── Suthana_Zenodo_Conversion.py  ← the conversion of the deposit to NWB
```

## A capsule

The layout is that of [`gao-shepherd-2026/`](https://github.com/brain-bbqs/reproforce/pull/3), which follows the job capsules of [DANDI Compute](https://github.com/dandi-compute/dandi-compute-core) and [DANDI Validations](https://github.com/dandi-validations/dandi-validations).

```
capsules/{claim}/
├── dataset_description.json  ← a BIDS study dataset: what the capsule tests, its code, its source, and under
│                                "Capsule" the command, inputs and outputs that run_capsule.py runs
├── code/        ← run.sh, the command datalad run executes, and claim.py, the analysis
├── sourcedata/  ← dandiset-000479_assets.tsv: the asset the capsule reads, pinned by asset ID and SHA-256
├── logs/        ← duct_info.json, duct_usage.jsonl, duct_stdout, duct_stderr: duct's records of the run;
│                  run.json: the DataLad run record and the commit it made; environment.json: every version
└── derivatives/ ← claims.json, claims.jsonld, and the tables and figures behind them
```

`derivatives/claims.json` holds one entry per number or test behind the capsule's statement:

- `statement` and `location`: what the paper says, and where.
- `reported`: the value the paper gives.
- `value`, `text` and `unit`, or `test` and `supported`: what this capsule computed.
- `agreement`: the criterion that compares the two, and its `outcome`.
- `evidence`: how the value was computed, and what the Dandiset did not say.

An outcome is one of:

- **reproduced**: the value agrees by the stated criterion, or the test supports the statement.
- **qualitatively reproduced**: the direction and conclusion hold, the number does not, or the paper gives no number.
- **not reproduced**: neither holds with this reimplementation.
- **not testable**: the Dandiset lacks what the claim needs (`untested_claims.tsv`).

`derivatives/claims.jsonld` says the same in JSON-LD.
Each claim is a `schema:Claim` that appears in the paper (by DOI) and was generated by the capsule's run, a `prov:Activity` that used the Dandiset asset by its archive ID, URL and SHA-256.

### The criteria

[`code/navigation/criteria.py`](code/navigation/criteria.py) holds three criteria that every capsule shares, so that none is fitted to one result:

- **A number** is reproduced if it rounds to the number the paper prints, and qualitatively reproduced within 20% of it with the same sign.
- **An interval** is reproduced if both bounds round to the printed ones, and qualitatively reproduced if it lies on the same side of zero.
- **A P value** is reproduced below the printed bound, or within a factor of three of a printed value on the same side of 0.05, and qualitatively reproduced on the same side of 0.05.

A claim without a number has a criterion of its own in its `claim.py`.
The criteria were written after the file had been read and its values compared with the paper's, and before any capsule ran, so they are not blind to the data.

## Running

The capsules need Python 3.13 with `requirements.txt`, and DataLad, git-annex and duct on the `PATH`:

```bash
uv venv --python 3.13 .venv && uv pip install --python .venv -r seeber-suthana-2024/requirements.txt
```

```bash
uv tool install datalad && uv tool install git-annex && uv tool install con-duct
```

Run from the repository root, with the environment active:

```bash
source .venv/bin/activate && python seeber-suthana-2024/code/run_capsule.py fig3e-consistency-across-sites
```

```bash
python seeber-suthana-2024/code/run_capsule.py --all && PYTHONPATH=seeber-suthana-2024/code python seeber-suthana-2024/code/summarize.py
```

A run downloads the 13.6 MB asset its manifest names into `~/.cache/reproforce` (or `$REPROFORCE_CACHE`), and refuses it if its SHA-256 has changed.
`deposit-agreement` also downloads the deposit's archive (13.4 MB), and refuses it if its MD5 has changed.
`run_capsule.py` runs `code/run.sh` with `datalad run --explicit`, wrapped in duct, which saves the outputs in one commit per capsule, and then saves the logs of all of them in one more.
Each run's commit message is DataLad's record of the run, so `datalad rerun <commit>` repeats it in any clone.
A squash merge rewrites that message, so `logs/run.json` keeps a copy of the record with the commit it was made in.
The random draws of the permutation and bootstrap tests come from a fixed seed, so a rerun writes the same numbers.

After the Dandiset's file is replaced, pin the new asset and rerun:

```bash
PYTHONPATH=seeber-suthana-2024/code python seeber-suthana-2024/code/pin_assets.py --all
```

## Adding a capsule

1. Start it with `PYTHONPATH=seeber-suthana-2024/code python seeber-suthana-2024/code/new_capsule.py {claim} --title ... --description ... --assets "sub-group/sub-group.nwb"`.
2. Write `code/claim.py`, with the paper's statement, the reported value and the criterion, ending in `stamped.claims.write_claims`.
3. Pin its asset with `pin_assets.py`, run it with `run_capsule.py`, and run `summarize.py`.

## Where the tooling came from

`code/stamped/` and the four scripts beside it are the generic tooling of the Shepherd project ([pull request 3](https://github.com/brain-bbqs/reproforce/pull/3), `gao-shepherd-2026/code/`, at commit `647e332`):

| Here | From | What changed |
| --- | --- | --- |
| `stamped/dandiset.py` | `foodsniff/dandiset.py` | Nothing but formatting. |
| `stamped/claims.py` | `foodsniff/claims.py` | The paper, the Dandiset and the repository come from `project.json`. Two helpers added. |
| `stamped/tables.py` | the generic part of `foodsniff/capsule.py` | Nothing. |
| `new_capsule.py`, `pin_assets.py`, `run_capsule.py`, `summarize.py` | the scripts of the same names | Paths and titles come from `project.json` and from where the script lies. |

`requirements.txt` is the Shepherd project's, so both projects run in one environment.
The repository's `.datalad/config` and `.noannex` are the same files as on that branch. The root `README.md` and `.gitignore` differ, and need merging by hand.

The tools are copied and not shared, for two reasons.
Pull request 3 is not merged, so this branch cannot import from it.
And every Shepherd capsule records `gao-shepherd-2026/code/foodsniff` as an input of its run, so moving that code would change those records.
The copy here holds nothing specific to this paper: once both are merged, `stamped/` and the four scripts can move to the repository root, and the Shepherd project needs only a `project.json` to use them.

## Where the Methods leave the computation open

The deposit holds plotting scripts and no analysis code, so the statistics follow the paper's Methods.
`code/navigation/statistics.py` quotes the sentence each function follows.
Where the Methods do not settle it, the capsules do this:

- **Delta**, the reconstruction error, is not defined in the paper. The median size of the error angle, in radians, gives the printed 0.63 and -0.43.
- **Permutation test of Fig. 3d.** "Multilevel block permutation tests while restricting exchangeability blocks to each participant": the condition labels of each channel are exchanged at random. Exchanging whole participants allows 32 permutations, and cannot give the printed P < 0.001.
- **Intervals of Fig. 3d.** "Cluster bootstrap": participants are resampled, then the channels of each. The upper bounds come out lower than printed (0.22 and 0.34 against 0.26 and 0.36).
- **Cohen's d** is over the pooled standard deviation of the channels. Over the control condition's alone it is 1.78 and 3.13, closer to the printed 1.83 and 3.06 and still not equal.
- **Mixed-effects model of Fig. 3e.** Maximum likelihood with residual degrees of freedom, the defaults of MATLAB's `fitlme`. The between-participant variance is estimated as zero. Slope, interval and P come out as printed.
- **Intervals of Fig. 4.** The method is not named. Resampling single samples gives the printed bounds in all six cases, so the paper's intervals treat neighbouring time points as independent.
- **Shift tests of Fig. 4.** "Randomly shifting [...] 10,000 times": every circular shift of the averaged series is used. The paper may have shifted single trials. The route structure repeats once a segment, so shifts by a whole segment keep much of the correlation, and P is 0.02 here where the paper prints 0.003 and < 0.001.
- **The stored reconstruction errors are not the angle between the stored reconstruction and the stored route structure.** They differ by a median of 0.44 rad, so the errors were computed from something the deposit does not hold, presumably the estimates of single cross-validation folds.

## What pull request 2 had, and what became of it

| Pull request 2 | Here |
| --- | --- |
| `Suthana_Zenodo_Conversion.py` read a path on one laptop. | It takes `--data` and `--out`, and runs. On the deposit it regenerates every array of the file in the archive ([`dandiset-000479/`](dandiset-000479/)). |
| `code/generate-figures/`, one script a figure, each reading `Zenodo_compressed_groupSubject.nwb` from the working directory. | Kept as they were. The capsules read the file through `navigation.nwb` instead, and the capsules of Figs. 2a, 2e, 3d, 3e, 4d, 4e, 4g and 4h draw their panel. Two of the scripts depart from the authors' MATLAB: `fig_4d.py` correlates the left and right routes end to end, where `plot_Figure4.m` sums them (r = 0.30 only for the sum), and `track2img` averages overlapping brush strokes, where `track2Img.m` overwrites them. |
| To do: a DataLad dataset for `rerun`. | The repository is one, and every capsule run is a `datalad run` record. |
| To do: linting. | `pyproject.toml` configures ruff, and the new code passes `ruff check` and `ruff format`. The scripts of pull request 2 are excluded. No workflow runs it yet. |
| To do: clean up the code. | Done for the conversion script's paths only. The figure scripts and the notebook are untouched. |
| To do: save outputs. | Each capsule saves its tables, figures and claims under `derivatives/`, in the commit of its run. |
| To do: dump the plotted data from MATLAB and compute an error. | The authors' scripts plot the deposit's arrays as they are, so the arrays are the plotted data. `deposit-agreement` compares the 48 that the Dandiset holds or allows to be recomputed: the error is zero. No figure was redrawn in MATLAB. |

`envs/Dockerfile` and `derivatives/` of pull request 2 are unchanged. The Dockerfile installs unpinned packages and was not built here.

## How the capsules follow the STAMPED principles

| Property | How the capsules meet it | Where they stop short |
| --- | --- | --- |
| **Self-contained** | Each capsule names its code, its command and the asset it reads, with digests. | The asset is named, not held: a run downloads it. The shared code lives beside the capsules, not in each. |
| **Tracked** | Inputs are pinned by SHA-256 and checked on download. DataLad records the command, inputs and outputs of every run. | The Dandiset has no published version, so the pin is per asset. |
| **Actionable** | `run_capsule.py` reruns a capsule, and `datalad rerun` repeats any recorded run. | |
| **Modular** | One claim per capsule, each with its own inputs and outputs, none reading another's. | Capsules are directories of this repository, not datasets of their own. |
| **Portable** | Commands use paths relative to the repository root, and the Python environment is pinned exactly. | The environment is a pinned package list, not a container image. |
| **Ephemeral** | A capsule runs from a fresh clone, and starts from an empty `derivatives/`. | Capsules are run by hand, not by a workflow. |
| **Distributable** | The repository and the Dandiset are public. | Neither has an archived release yet. The deposit is CC-BY-NC-ND-4.0 where the Dandiset is CC-BY-4.0 ([issue 6](https://github.com/brain-bbqs/reproforce/issues/6)). The deposit's files are not copied here, but files made from the Dandiset repeat its values: tables and figures of the capsules, and the saved output of the notebook. |
