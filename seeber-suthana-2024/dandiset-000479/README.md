# Packaging review of EMBER Dandiset 000479

[Dandiset 000479](https://dandi.emberarchive.org/dandiset/000479/draft), "Human neural dynamics of real-world and imagined navigation", holds the data of Seeber et al. (2025).
This directory records what its one file holds, what is wrong or missing, which corrections are ready, and what needs the authors.

**Nothing in the archive has been changed.**
The corrections below exist as a script and were applied to a copy of the file outside the repository.
Replacing the asset, and any change to the Dandiset's own metadata, waits for a go-ahead.

## What the Dandiset holds

000479 is an open draft with no published version, and the archive reports it as valid.
It has one asset, `sub-group/sub-group.nwb` (13.6 MB, SHA-256 `7d5cf520…5a44`, pinned in `assets.tsv`).

The file holds no recording.
It is a conversion of the authors' deposit, [Zenodo 10.5281/zenodo.13743052](https://doi.org/10.5281/zenodo.13743052): four MATLAB files with the arrays that the authors' scripts plot as Figs. 1 to 4.
It uses the `ndx-multisubjects` extension to describe five participants in one file.
`contents.tsv` lists every dataset with its type, shape, unit, clock and description.

| Where in the file | What it is | Figure |
| --- | --- | --- |
| `general/SubjectsTable` | Five participants, `S1` to `S5`: age, sex, species | Methods |
| `general/extracellular_ephys/electrodes` | 18 bipolar channels, 3 or 4 a participant, each with the regions of its two contacts | Methods |
| `processing/task/instructed_routes` | Corner points of the left and the right route | 1a |
| `processing/ecephys/processed_broadband_iEEG`, `processed_theta_iEEG` | 5 s of z-scored iEEG and its theta band, four channels of `S4` | 1d |
| `processing/behavior/average_walks` | The average walk of each participant on each route, 250 Hz | 2a |
| `processing/ecephys/wavelet_power_left_walks`, `wavelet_power_right_walks` | Trial-averaged time-frequency power of one channel of `S4` | 2b |
| `processing/analysis/walking_spatial_theta` | Group mean theta of the left anterior hippocampus along each route | 2c |
| `processing/ecephys/time_freq_turns`, `avg_theta_turns`, `avg_theta_turns_sem`; `processing/behavior/hip_speed`, `hip_angular_velocity` | Group means from 3 s before to 1 s after a turn | 2d,e |
| `processing/ecephys/P4_theta_trials` | Theta of 35 time-warped trials of one channel of `S4` | 3b |
| `processing/analysis/walk_theta` | Theta along each route in real-world and imagined navigation | 3a,c |
| `processing/analysis/corr_theta` | Temporal consistency of each channel in each of three conditions | 3d,e |
| `processing/analysis/route_models` | The route structure, and its reconstruction in real-world and imagined navigation | 4a-c |
| `processing/analysis/reconstructed_route_rep`, `scratch/n_seg` | The same with every segment brought to one length, for three conditions | 4d,e |
| `processing/analysis/rel_pos_theta` | Theta by relative position within a segment, 18 channels | 4f |
| `processing/analysis/route_probability_maps` | Histograms of actual against estimated position, three conditions | 4g |
| `processing/analysis/circular_reconstruction_error` | 15,075 reconstruction errors per condition | 4h |

## How the file was checked

| Check | Result |
| --- | --- |
| Every array of the deposit against its copy in the file, value by value (capsule [`deposit-agreement`](../capsules/deposit-agreement/)). | 48 of 48 arrays identical, bit for bit, 1,735,747 values. 6 of the deposit's 54 variables are not in the file (below). |
| The conversion script of pull request 2, given its paths as arguments and run on the deposit, against the file in the archive (`compare.py`). | Every array is the same. The script writes a different session description, start time and identifier, and wavelet frequencies that differ in the last digit (2e-15). So the file in the archive came from an earlier state of the script. |
| The deposit's files in the lab's staging Dandiset 000530, under `sourcedata/raw/Seeber_etal_2024_data_code/`, against Zenodo's. | 10 of 10 files have the same SHA-256. |
| `pynwb.validate` | No error. |
| NWB Inspector, with the DANDI configuration | 1 critical (`Subject is missing`, which follows from the multi-subject extension) and 11 suggestions. |
| The capsules of this project read the file. | 17 of 17 run. |

## Corrections that need no decision from the authors

Each follows from the deposit, its scripts or the paper, and `repackage.py` applies all of them to a copy.
`repackage_check.tsv` is the full comparison of that copy with the original: 34 differences over 135 datasets and 675 attributes, each of them one of these.

| Finding | Correction |
| --- | --- |
| `session_description` is "test multi subjects". | A sentence that says what the file is. |
| `hip_speed_turns` and `hip_angular_velocity_turns` start at 0 s. The deposit's `plot_Figure2.m` draws both from 3 s before a turn, as the theta series beside them are stored. | `starting_time` of -3 s. |
| `hip_speed_turns` has the unit `m/s^2`. The deposit labels it `v [m/s]`, and the paper gives speed in metres per second. | `m/s`. |
| The table `reconstructed_route_rep` and its data column say the values are "averaged over 0.5-s time bins". They hold every sample at 250 Hz; only the points of Fig. 4d are such means. Its `condition` column does not name the value `baseline_model` that four rows carry. | Descriptions that say what is stored. |
| `avg_theta_turns_sem` has the description of the mean. `route_probability_maps` does not say which axis is the actual position. `corr_theta` does not say that its values are averages of 1,000 splits. Typing errors ("recontsructions", "walkling", "fo control"). | Descriptions corrected. The axes follow `plot_Figure4.m`: rows are the actual position. |
| The control condition's reconstruction along the routes (`Ctrl_recon_L`, `Ctrl_recon_R` of the deposit) is missing, where the real-world and imagined ones are present. | Four more rows in `route_models`. |
| The turn times of the example participant (`P4_turn_left`, `P4_turn_right`: the vertical lines of Fig. 2b) and the bounds of the five segments of each route (`seg_left`, `seg_right`) are missing. No turn or segment time is in the file at all. | Two tables, `processing/task/example_turns` and `processing/task/route_segments`, in seconds. |
| `lab`, `keywords` and `related_publications` are empty. | Suthana Lab; the Dandiset's keywords; the paper's DOI. |
| `file_create_date` | One more entry, the time of the rewrite. |

The corrected copy was checked this way:

| Check | Result |
| --- | --- |
| `compare.py` walks both HDF5 trees. | Only the 34 intended differences. Every other dataset, attribute and object ID is the same. |
| `navigation.nwb.read`, which every capsule uses, on both files. | The same on all 24 fields, so every capsule would write the same result. |
| The added arrays against the deposit. | The 4 control rows, 8 turn times and 10 segments equal the deposit's values. |
| `pynwb.validate`, and reading the new tables with PyNWB. | No error. |
| NWB Inspector | 13 messages, against 12 for the original: the one on missing keywords is gone, and the two behavioural series now also start before 0 s. |

## What needs the authors

These change what the file says, or cannot be settled from the deposit and the paper, so they are listed and not applied.

| Finding | Question or proposal |
| --- | --- |
| **Ages.** The file gives 36, 45, 24, 39 and 30 years. The paper gives 24 to 40 years. | Which is right for the second participant? Capsule [`methods-participants`](../capsules/methods-participants/) reports the disagreement. |
| **Licence.** The Dandiset is CC-BY-4.0. The deposit it was converted from is CC-BY-NC-ND-4.0, which does not allow sharing adapted versions. | [Issue 6](https://github.com/brain-bbqs/reproforce/issues/6): the Dandiset should follow the deposit, which EMBER's list of licences does not allow yet. |
| **Institution.** The file names none. The paper and the deposit's scripts say University of California, Los Angeles, and the authors' addresses in `citation.cff` are at Duke University. | Which one should the file name? NWB asks for the institution where the experiment was performed. |
| **`individual_subj_link`** holds the names of five NWB files, one a participant. No such file is in the Dandiset, and the dates in the names are not recording dates. | Drop the column. |
| **Session time.** `session_start_time` is the moment of conversion, 9 April 2026, and the archive lists that as the acquisition session. | A file of figure data has no session. Agree on a convention, for example the date of the paper, and say so in the description. |
| **Which channel?** `P4_theta_trials` and both `wavelet_power` series hold one channel of `S4`, and link all four of its electrodes or none. `walking_spatial_theta` is "one channel per participant" of the left anterior hippocampus, unnamed. `P4_theta_trials` does not say which route its 35 trials walked. | Name the channel of each, and the route. |
| **Left anterior hippocampus.** The electrode table gives a side and two regions for each channel, such as `Left HP/PRC`, and no coordinates. Which channels are anterior, and which Fig. 3e draws in red, cannot be read from the file. | Add a column for the channels of the left anterior hippocampus, and coordinates if they can be shared. |
| **Participant names.** The file names participants `S1` to `S5`, the paper `P1` to `P5`, and series of `S4` are named `P4_…`. | Use one. |
| **Units.** The z-scored `ElectricalSeries` carry the unit volts, which the type forces. `hip_angular_velocity_turns` is in "degrees/s" and peaks at 0.44. The wavelet power is in `uV^2` though the iEEG beside it is z-scored. | Store z-scores as `TimeSeries`. State the true unit of the angular velocity and of the power. |
| **Theta band.** The paper uses a theta range for each participant (Supplementary Table 1). The file states none, and describes one series as "4-12 Hz". | Add the range of each participant. |
| **Wavelet bands.** Every band of the three `DecompositionSeries` has equal lower and upper limits. | Give the bandwidth of each wavelet, or say that the limits are centre frequencies. |
| **Layout.** One file under `sub-group/` holds five participants, so the archive counts one subject, lists no species, age or sex, and NWB Inspector reports a missing subject. Tables with a single row hold matrices (`route_probability_maps`, `circular_reconstruction_error`), and complex errors are split into two real columns. | Decide whether figure data belong in NWB in this form. A table per figure panel in a plain format beside the recordings would say the same with less. |
| **The recordings** behind the paper are not public. Most of the claims that are not tested need them ([`../untested_claims.tsv`](../untested_claims.tsv)). | Whether and when they can be opened. |
| **The Dandiset's own metadata.** The funder is spelled "National Institues of Health"; the keyword "memory " ends in a space; three contributors have no role; "Martelo, Mauricio Vallejo" is "Vallejo, M." in the paper; the grants K99NS126715 and the Keck award of the paper are missing; the related resource for the conversion script points at `suthana/`, where pull request 2 moves it; no version has been published, so there is no DOI. | The spelling, the space and the link need no decision and wait only for a go-ahead. The rest is for the authors. |

## What was not checked

- **The deposit against the paper's source data files.** The paper has Source Data for Figs. 3 and 4 on the publisher's site, which was not reachable from here. The deposit is taken to be the same data.
- **The figures.** No figure was redrawn in MATLAB, and no drawn figure was compared with the paper's by eye or by pixel. The arrays the authors' scripts plot were compared instead, which is exact.
- **Neurosift.** The file was not opened in Neurosift.
- **`dandi validate` against the archive's schema** stopped where it needs a host this session cannot reach. It reported the missing subject and nothing else before that.
- **The corrected copy was not uploaded anywhere**, so how the archive summarises it is not known.

## The files and scripts here

| File | What it is |
| --- | --- |
| `assets.tsv` | The one asset, pinned by asset ID, blob and SHA-256. |
| `contents.tsv` | Every dataset of the file as it is in the archive. |
| `audit.py` | Writes both. |
| `repackage.py` | Writes a corrected copy of the file, and changes nothing else. |
| `compare.py` | Compares two NWB files object by object. |
| `repackage_check.tsv` | Every difference between the original and the corrected copy. |

To repeat the review, from the repository root with the environment of [`../README.md`](../README.md):

```bash
PYTHONPATH=seeber-suthana-2024/code python seeber-suthana-2024/dandiset-000479/audit.py
```

```bash
PYTHONPATH=seeber-suthana-2024/code python seeber-suthana-2024/dandiset-000479/repackage.py ~/.cache/reproforce/sha256/7d5cf520790956e8094e90f446ba69abbc0a7c533793a6dc8629031604175a44 /scratch/corrected/sub-group/sub-group.nwb
```

```bash
python seeber-suthana-2024/dandiset-000479/compare.py ~/.cache/reproforce/sha256/7d5cf520790956e8094e90f446ba69abbc0a7c533793a6dc8629031604175a44 /scratch/corrected/sub-group/sub-group.nwb --out seeber-suthana-2024/dandiset-000479/repackage_check.tsv
```

## If the replacement is approved

1. Register the original file in the lab's staging Dandiset 000530 under `sourcedata/raw/{name}_source/sub-group/sub-group.nwb`, holding the same blob, which moves no data. The deposit's own files are already there under `sourcedata/raw/Seeber_etal_2024_data_code/`. The folder name is to be confirmed.
2. Upload the corrected copy in place of the asset, download it again, and compare it with the copy checked here.
3. Pin the new asset in every capsule, run them again, and confirm that every table and outcome is the same.
