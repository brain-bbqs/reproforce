# Annotations from the authors' deposit

Tables taken from `source_data.zip` of [Zenodo 10.5281/zenodo.18634310](https://doi.org/10.5281/zenodo.18634310) (Gao and Barrett, CC-BY-4.0) by `../code/extract_annotations.py`, each row keyed by the path of an NWB file in EMBER Dandiset 000463.
EMBER Dandiset 000463 holds none of this, and the capsules cannot run without the first table.
Times are seconds on the clock of the NWB file's acquisition channels.

| File | Rows | From | What |
| --- | --- | --- | --- |
| `handling_windows.tsv` | 182 videos | `INSP_df_all2.pkl`, `*_event_t.pkl` | The food-handling window the authors set by hand, and for the thermistor mice the food in hand (P pellet, S seed, F, N none) with the first and last inspiration start that carry its label. |
| `laser_trains.tsv` | 186 trains | `*_event_t.pkl` | The photostimulation trains the authors kept. |
| `published_fig1_events.tsv` | 344 events | `sniff_df_P_6mice.pkl` | The food sniffs of Fig. 1, each with its inspiration start. |
| `published_sniffs.tsv` | 1,098 events | `*_event_t.pkl` | Every food sniff of the per-video event files. |
| `behaviour_epochs.tsv` | 151 epochs | `fig4_events/*_event_t.pkl` | Behaviours scored by eye for Fig. 4, such as foraging and rearing. |

A video is matched to an NWB file by its subject and time stamp.
Eleven identifiers in the Dandiset lost the last digits of the time stamp, so the longest identifier that the video's stamp starts with is taken.
Every video of the deposit matched one file.

To write the tables again:

```bash
PYTHONPATH=gao-shepherd-2026/code python gao-shepherd-2026/code/extract_annotations.py
```
