# Packaging review and repackaging of EMBER Dandiset 000463

[Dandiset 000463](https://dandi.emberarchive.org/dandiset/000463/draft), "Mouse food sniff", holds the data of Gao et al. (2026).
This directory records what its files held, what has been changed in the archive, how each change was checked, and what is left for the authors.
It follows up the review in [brain-bbqs/bbqs-ash#22](https://github.com/brain-bbqs/bbqs-ash/issues/22).
The scripts that made and checked every change are in [`../code/dandiset-000463/`](../code/dandiset-000463/), and the tables here are what they wrote.

## What changed in the archive

In December 2026 every NWB file of 000463 was replaced, every video re-encoded, and events and series derived from the recordings added to the files.

| | Before | Now |
| --- | --- | --- |
| Assets of 000463 | 3,372: 533 NWB files and 2,839 AVI segments | 1,025: 533 NWB files and 492 MP4 videos |
| Size of 000463 | 3,259.7 GB | 41.9 GB |
| Videos | 3,246.0 GB, raw frames, 1 to 12 files a session | 31.25 GB, H.264, one file a session |
| NWB files | 13.64 GB | 10.60 GB |
| Original files | in 000463 | in the lab's staging [Dandiset 000528](https://dandi.emberarchive.org/dandiset/000528/draft), under `sourcedata/raw/mouse_food_sniff_source/`: the 533 NWB files and the 2,839 AVI segments, 3,259.7 GB |

000463 is a draft with no published version, and the archive reports it as valid.

**Every original file is kept in 000528**, the lab's staging Dandiset, at `sourcedata/raw/mouse_food_sniff_source/` followed by the path it had in 000463, and holding the same blob: the video segments, and the NWB files as they were before they were replaced.
The archive stores a file once by its checksum, so registering them there moved no data.
Each original NWB file there names the segments beside it.
`assets_original.tsv` lists the asset ID, blob, SHA-256 and URL of each original NWB file.

000528 is embargoed, so only its owners can list it.
The original files were public in 000463, and the archive still marks them open, so one stays downloadable by its blob URL.
The originals were first registered in Dandiset 000696, made to hold them during the replacement, which is no longer needed.

### What changed in an NWB file

| Change | Files |
| --- | --- |
| `AnalogInput.data` was stored as channels by time. It is now time by channels, as NWB requires. | 109 of 179 (the other 70 hold one channel and have no channel axis) |
| `DigitalInput.data`, the same. | 179 of 179 |
| The descriptions of both numbered "rows". They now number "columns". | 179 |
| Neither array was chunked or compressed. Both are chunked and gzip-compressed. | 179 |
| The `ImageSeries` named 1 to 12 AVI segments, in 440 files with Windows backslashes. It names one MP4 from frame 0, with a relative path and forward slashes. | 492 |
| The `ImageSeries` gave one timestamp per segment. It gives one per frame, equal to the pose-estimation timestamp of that frame. | 138 with acquisition channels |
| The same, where the pose estimation runs from 0 at 300 Hz: the `ImageSeries` has `starting_time` 0 and `rate` 300. | 354 |
| The description of `AnalogInput` named two channels where the file holds one. It says "Thermistor". | 70 |
| The description of `DigitalInput` named three channels where the file holds two. It names the two. | 90 |
| The laser's trigger was only a channel of `DigitalInput`. Its trains and its pulses are also tables of events, `intervals/optogenetic_stimulation` and `intervals/optogenetic_pulses`. | 87 with laser pulses |
| The files held keypoints and nothing derived from them. They also hold the hand-nose distance, `processing/behavior/hand_nose_distance`. | 492 with pose estimation |
| No file marked when the mouse handled food. The window the authors set by hand is `intervals/food_handling`. | 182 the authors set one for |
| No file held food sniffs. Initial estimates by the published detection are `intervals/food_sniff_estimates`, and the authors' own events `intervals/food_sniffs_published` and `intervals/food_sniffs_figure_1`. | 148, 84 and 65 |
| The food of a session was only in its identifier. A one-row `intervals/trials` gives the food, the day and whether the food is novel. | 93 whose identifier names the food |
| `file_create_date` has one more entry, the time of the rewrite. | 533 |

Nothing else changed: apart from these additions, the HDF5 tree, the object IDs, every other dataset and every other attribute are the same.
`foodsniff.nwb.time_first` reads either layout, so the capsules run on the files before and after.

### Laser events

The files recorded photostimulation only as the TTL trigger of the laser, the second channel of `DigitalInput`.
The 87 files in which the laser fired now also hold two `TimeIntervals` tables, on the clock of the acquisition channels, which the pose estimation and the video share:

| Table | Rows | Columns |
| --- | --- | --- |
| `intervals/optogenetic_stimulation` | 516 trains | `start_time` and `stop_time`, from the start of the train's first pulse to the end of its last; `number_of_pulses`; `pulse_frequency` in Hz; `pulse_width` in seconds |
| `intervals/optogenetic_pulses` | 34,558 pulses | `start_time` and `stop_time`, from a rise of the trigger to its next fall; `train`, the row of the other table |

A train ends at a pause: an interval between the starts of two pulses that is longer than 0.5 s, or longer than one and a half times the shorter of the intervals before and after it.
Judging a pause by its neighbours keeps a train at 20 Hz whole in a session that also has trains at 50 Hz, and separates two trains triggered within a tenth of a second of each other.
By this rule every train has evenly spaced pulses of 5 ms, at 50 Hz in 507 trains and at 20 Hz in 9, and holds 5, 10, 30 or 100 pulses.
One train holds 93, in `sub-vgc01_ses-20250712T194620`, where the recording ends during it.
The capsules do not use these tables: they read the laser channel and group pulses less than 0.5 s apart.

Any series of a file can be aligned to either table.
In [Neurosift](https://neurosift.app), a `TimeIntervals` table offers that as "Event Related Signal", against any series with a clock: the thermistor, the keypoints, or the digital channels.
The view opens with a window from 2.5 s before each event to 5 s after, and with that window it stopped with "Maximum call stack size exceeded" on these files, in the build tested: at 50 kHz a window of 4 s already holds more samples than the view's plotting code takes in one call.
A shorter window works, and can be given in the address of the view, as `#ta_win=-0.5,1` at its end.

The tables say when the laser was triggered and nothing else.
The paper gives a 470 nm laser at 7.5 mW at the fibre tip, over the olfactory bulb or the motor cortex, but which site a session used is not in its file (see "What needs the authors").

### Hand-nose distance, food sniffs and food

`add_behaviour.py` added these from the pose estimation of each file, from the tables of `../annotations/`, which come from the authors' Zenodo deposit (10.5281/zenodo.18634310, CC-BY-4.0), and from the session identifiers.

| Addition | Files | What it holds |
| --- | --- | --- |
| `processing/behavior/hand_nose_distance` | 492 | The distance in pixels from the nose tip to the midpoint of the two hands, as the published code computes it, on the clock of the pose estimation. It is NaN in the frames that code does not trust, which leaves a value in a third of the frames of a typical file. |
| `intervals/food_handling` | 182 | The window in which the mouse handles food, set by hand by the authors, and for the 81 files of the thermistor mice their label of the food in hand. |
| `intervals/food_sniff_estimates` | 148, 980 sniffs | The food sniffs the published detection finds inside that window, with the parameters of the deposit's example notebook: the time of each and how far the distance dips, in pixels. |
| `intervals/food_sniffs_published` | 84, 1,098 sniffs | The food sniffs of the authors' event file for the video, with the amplitude it gives. |
| `intervals/food_sniffs_figure_1` | 65, 344 sniffs | The food sniffs of the authors' table for Fig. 1, each with the start of the inspiration it is paired with. |
| `intervals/trials` | 93 | One row for the recording: `food`, `day`, `food_exposure_day` and `novel`. |

**The estimates are initial, and are not the paper's events.**
Within 10 ms, they match 327 of the 1,093 events of the authors' event files and 155 of the 344 of their Fig. 1 table, in the files that have both.
The deposit does not record the parameters or the curation behind the authors' events, which is why the two are kept in separate tables.
A later analysis can replace `food_sniff_estimates` without touching the authors' tables.

**Only files with a window have estimates.**
The detection measures each dip of the distance against a baseline taken inside the window.
Run over the whole of a recording, it finds 314 of the 980 sniffs it finds inside the windows, so the 311 files without a window were given none.
Of the 181 files with a window and pose estimation, 33 have no estimates because the detection finds no sniff in the window.

**A sniff is an instant.**
A row of `TimeIntervals` needs a span, so `stop_time` is one video frame after `start_time`, which is the time of the sniff.

**Food and novelty come from the identifiers.**
The identifiers of `ADPTM01` to `ADPTM03` name the food and the day: sunflower seeds on days 1 to 3, pellets on days 4 to 6.
`food_exposure_day` is the rank of a recording's day among the days on which the mouse's identifiers name that food, and `novel` is true on the first, which is when the paper calls a food novel: 30 of the 93 recordings.
One recording of `ADPTM01`, made on 18 March 2025 after the pellet days, is labelled day 3 of sunflower seeds like those of 10 March, and is given the same day.
No other file names its food, so no other file has a trial (see "What needs the authors").

**Novelty and food sniffs do not meet in one file.**
The 93 files with a trial have no food-handling window, in the Dandiset or in the deposit, and therefore no estimates.

The capsules do not read these additions.
They compute the distance and the food sniffs themselves, from the same code.

In Neurosift, the "Event Related Signal" view on `food_sniff_estimates` draws the thermistor or the hand-nose distance around each sniff, with a window such as `#ta_win=-0.2,0.2` (see "Laser events" for why the window must be short).

### What changed in a video

The originals are raw 480 by 480 frames in AVI, about 6 GB for a session of one minute.
Their container claims 60 frames a second, where the camera ran at 300.
They come in three layouts:

| Layout of the originals | Sessions | Original size | Size now |
| --- | --- | --- | --- |
| I420 segments of 3,106 frames, 4 to 12 a session | 464 | 2,906.0 GB | 28.88 GB |
| One 24-bit BGR file (`msn01`, `msn02`) | 27 | 335.9 GB | 2.34 GB |
| One 8-bit file with a grey palette (`sub-ADPTM01_ses-20250318T115016`) | 1 | 4.15 GB | 0.04 GB |

Each session now has one MP4: H.264 High profile, 4:2:0, constant rate factor 13, 300 frames a second, a key frame every 300 frames, and the index at the start of the file so that it plays as it streams.
It is named after the first segment, for example `sub-ADPTM01/sub-ADPTM01_ses-20250304T113331_image/18de391a-9453-43c8-ab6d-88bda4acdb6a_external_file_0.mp4`.
A session's video is 44 to 328 times smaller than its segments, 115 times at the median.

The encoding is lossy.
The rate factor was chosen on one session (`sub-ADPTM01_ses-20250304T113331`, 18,000 frames, 6.22 GB of segments):

| Encoding | Size | Smaller by | PSNR (mean, worst frame) | SSIM |
| --- | --- | --- | --- | --- |
| H.264, lossless | 1,048 MB | 6 times | identical | 1 |
| H.264, constant rate factor 10 | 67.5 MB | 92 times | 46.3 dB, 43.5 dB | 0.978 |
| **H.264, constant rate factor 13** | **28.4 MB** | **219 times** | **45.8 dB, 42.7 dB** | **0.976** |
| H.264, constant rate factor 16 | 14.6 MB | 425 times | 45.5 dB, 41.8 dB | 0.975 |
| H.264, constant rate factor 20 | 7.4 MB | 837 times | 44.9 dB, 40.4 dB | 0.973 |

The frames are dark and noisy, and what a lossy encoding loses first is that noise, which is why the lossless file stays large and the others differ little from each other.

## How the changes were checked

Each check names the script that makes it, in `../code/dandiset-000463/`.

| Check | Script | Result |
| --- | --- | --- |
| Every original segment was an asset of 000696 before it left 000463. The script refuses a session otherwise. | `reencode_videos.py` | 2,839 of 2,839 |
| Every original file is an asset of 000528 under `sourcedata/raw/mouse_food_sniff_source/`. The NWB files have the blob, size and SHA-256 of `assets_original.tsv`, and every segment one names is there at the path it names, with the count and size `videos.tsv` gives for the session. | `check_sourcedata.py` | 533 of 533 NWB files, 2,839 of 2,839 segments, 492 of 492 sessions. Three downloaded from 000528 and checked against their SHA-256. |
| Each downloaded segment has the SHA-256 the archive records, and each MP4 holds as many frames as its segments together. | `reencode_videos.py` | every segment and 492 of 492 videos, at encoding time |
| Each MP4, probed in the archive, is H.264 High, 4:2:0, 480 by 480, 300 frames a second, and holds as many frames as the session has pose rows. | `video_table.py` | 492 of 492 (`videos.tsv`), 8,911,940 frames |
| Each replaced NWB file equals its original apart from the changes listed above. The script walks both HDF5 trees. | `compare_replaced.py` | 533 of 533, over 64,548 datasets and 152,183 attributes (`replacement_check.tsv`) |
| Where the file holds acquisition timestamps, every video frame time equals the pose timestamp of that frame. | `compare_replaced.py` | 138 of 138 |
| In those files, a frame's time is the time of its falling edge on the camera's exposure channel, to the sample. The 19,067 frames past the last edge, in 14 sessions, have the times the pose estimation gives them. | `check_video_times.py` | 138 of 138, over 2,488,084 frames |
| The tables of laser events, derived again from the laser channel of the original file: every pulse is a row, and the trains are cut at the pauses and nowhere else. | `compare_replaced.py` | 87 of 87 files, 516 trains, 34,558 pulses |
| Every train has evenly spaced pulses: the longest interval between the pulses of a train is at most 1.002 times its shortest. | `check_laser_trains.py` | 516 of 516 trains |
| The hand-nose distance, the food-handling window, the tables of food sniffs and the trial of each file, built again from the original file, equal those of the replaced file. The distance is also computed a second way, from the keypoints of the original. | `compare_replaced.py` | 493 of 493 files with any of them |
| `pynwb.validate` reports no error. The `ImageSeries` names one video, and the archive holds it at that path. No MP4 is left that no file names. | `validate_files.py` | 533 of 533, 492 of 492 |
| NWB Inspector on a file laid out beside its video, as in the archive: it reports the missing session metadata listed below, and for a table of one row that such a table might be stored otherwise. | `inspect_files.py` | 2 files |
| NWB Inspector on one file of each of four layouts, before and after the rewrite: `check_data_orientation` and `check_regular_timestamps` no longer fire. | one-off, before the script above existed | 4 files |
| The 15 capsules, pinned to the replaced files and run again, write the same tables, figures and claim outcomes, byte for byte. Only the asset IDs and checksums in `claims.jsonld` differ. | `../code/run_capsule.py`, then `git diff` | 15 of 15, after each round of changes |
| The first 60 frames of one original of each layout, read by hand from the AVI bytes, against the same frames encoded: they agree upright (47.8, 46.5 and 40.6 dB for I420, 8-bit and 24-bit) and not upside down (24.0, 25.3 and 15.6 dB), and the luma PSNR measured by ffmpeg is 47.8, 47.8 and 45.7 dB. | `check_video_formats.py` | 3 originals |
| The keypoints of a pose row, drawn on the same frame of the archived MP4, land on the mouse when measured from the top left, and on empty background when measured from the bottom left (`sub-msn04_ses-20230718T142003`, at 10.39 s). | `overlay_pose.py` | 1 frame |
| Neurosift, built from its source (commit `b35c42c`) and run locally on files in the archive, lists the tables and offers "Event Related Signal" on them. The view draws the thermistor around each laser train with a window of 1.5 s and of 2 s, and around each estimated food sniff with a window of 0.4 s. | `neurosift_view.js` | 3 files |

What was not checked:

- **DeepLabCut was not run on the re-encoded videos.** The pose estimation in the NWB files was made on the originals. Whether the network gives the same keypoints on the MP4s is untested.
- **The estimated food sniffs were not checked by eye against the videos.** They are what the published code finds, and they differ from the authors' own events as said above.
- The PSNR of the whole of a session was measured only for the session of the table of encodings.
- Why Neurosift's view also stops on a keypoint series, sampled at 300 Hz, with a window of 4 s was not found. It draws one with a window of 0.3 s.
- The overlay shows that orientation and scale agree. It does not show that frames align one to one, since the mouse moves little over a few frames. That rests on the frame counts.

## The tables here and the scripts that write them

| Table | What it is | Written by |
| --- | --- | --- |
| `assets_original.tsv`, `audit_original.tsv` | The NWB assets as they were, and the audit of them. The counts of the review below come from this audit. | `audit.py`, before any file was replaced |
| `assets.tsv`, `audit.tsv` | The NWB assets as they are, and the same audit of them. | `audit.py` |
| `replacement_check.tsv` | One row per NWB file: its checksums before and after, what was compared, what it now adds, and any unexpected difference. | `compare_replaced.py` |
| `videos.tsv` | One row per session: its original segments, its MP4 in 000463, their sizes, the frame count, the original layout. | `video_table.py` |

The scripts of `../code/dandiset-000463/` that changed the archive:

| Script | What it does |
| --- | --- |
| `repackage.py` | Rewrites one NWB file with time-first, compressed acquisition arrays, descriptions of the channels held, and one video named with a time for every frame. It changes nothing else. |
| `backup_videos.py`, `backup_nwb.py` | Registered the original videos, and then the original NWB files, in Dandiset 000696, which held them during the replacement. |
| `reencode_videos.py` | For one session: downloads and checks the segments, encodes the MP4, rewrites the NWB file, and with `--replace` uploads both and removes the segments. |
| `reencode_all.py` | Runs `reencode_videos.py --replace` over every session that still has segments. |
| `replace_nwb.py` | Replaces the NWB files that have no video. |
| `align_video_times.py` | Sets the video frame times of a replaced file to its pose timestamps. It repaired the one file written before `repackage.py` did so itself. |
| `describe_channels.py` | Makes the descriptions of `AnalogInput` and `DigitalInput` name the channels a file holds. It corrected the 90 files written before `repackage.py` did so itself. |
| `add_stimulation_events.py` | Adds the two tables of laser events to a file with laser pulses. |
| `add_behaviour.py` | Adds the hand-nose distance, the food-handling window, the tables of food sniffs and the trial. |
| `in_place.py` | Downloads an NWB asset, lets one of the three scripts above change it, and replaces the asset. |
| `register_sourcedata.py` | Registers every original file in 000528 under `sourcedata/raw/mouse_food_sniff_source/`. |
| `archive.py` | The calls to the archive the scripts share. |

The scripts that only read:

| Script | What it does |
| --- | --- |
| `audit.py`, `compare_replaced.py`, `video_table.py` | Write the tables above. |
| `validate_files.py`, `inspect_files.py` | Validate the files with PyNWB, and run NWB Inspector on a file beside its video. |
| `check_sourcedata.py`, `check_video_times.py`, `check_laser_trains.py` | Check the originals in 000528, the frame times against the exposure pulses, and the laser trains. |
| `survey_sniff_detection.py` | Counts what the sniff detection finds with and without a window, and how its estimates match the authors' events. |
| `compare_encodings.py`, `check_video_formats.py` | Measure the encodings of the table above on one session, and check an original of each layout against its encoding. |
| `overlay_pose.py`, `neurosift_view.js` | Draw the pose on a frame of the archived video, and open a table in Neurosift's "Event Related Signal" view. |

The re-encoding took about 13 hours on four cores, three sessions at a time, and about four minutes a session.
To run it all again on a Dandiset laid out the same way, from the repository root:

```bash
python gao-shepherd-2026/code/dandiset-000463/backup_videos.py
```

```bash
python gao-shepherd-2026/code/dandiset-000463/reencode_all.py --work /scratch/videos --log /scratch/reencode.jsonl --workers 3
```

```bash
python gao-shepherd-2026/code/dandiset-000463/replace_nwb.py --work /scratch/nwb
```

```bash
python gao-shepherd-2026/code/dandiset-000463/add_stimulation_events.py --work /scratch/nwb
```

```bash
PYTHONPATH=gao-shepherd-2026/code python gao-shepherd-2026/code/dandiset-000463/add_behaviour.py --work /scratch/nwb
```

```bash
python gao-shepherd-2026/code/dandiset-000463/register_sourcedata.py
```

```bash
PYTHONPATH=gao-shepherd-2026/code python gao-shepherd-2026/code/dandiset-000463/audit.py
```

```bash
PYTHONPATH=gao-shepherd-2026/code python gao-shepherd-2026/code/dandiset-000463/compare_replaced.py
```

`compare_replaced.py` needs the original NWB files in the cache of `foodsniff.dandiset`, which `audit.py` fills when it runs before the replacement.
`backup_nwb.py` registered the original NWB files after they had been replaced, from the records the archive still kept of them; registering them before, as for the videos, would not depend on the archive keeping those records.
`register_sourcedata.py` read the originals from 000696, which has since been removed, so it would now start from the files of 000463 before they are replaced.

The capsules under `../capsules/` pin assets by SHA-256, and were pinned again after each round of changes.

## What the Dandiset holds

| Subjects | Files | Thermistor and TTL channels | Pose estimation | Video |
| --- | --- | --- | --- | --- |
| `msn01` to `msn07` (6 mice) | 81 | yes | yes, on the acquisition clock | one MP4 |
| `emg00` to `emg02` | 9 | yes | yes, on the acquisition clock | one MP4 |
| `vg02` to `vg07` (M2 silencing) | 26 | yes, with laser | yes, on the acquisition clock | one MP4 |
| `vgc00`, `vgc01`, `vgm100`, `vgm101` | 22 | yes, with laser | yes, on the acquisition clock | one MP4 |
| `vgc02`, `vgm102` | 8 | no | yes, from frame 0 at 300 Hz | one MP4 |
| `obchr03` to `obchr05`, `obgfp02` to `obgfp05` | 41 | yes, with laser | no | none |
| `ADPTM`, `mpn`, `CC`, `m26`, `RF` subjects (24 mice) | 346 | no | yes, from frame 0 at 300 Hz | one MP4 |

## What needs the authors

These change what the files say, so they are listed and not applied.

| Finding | Files | Question or proposal |
| --- | --- | --- |
| The camera wrote more frames than the exposure channel has pulses in 14 sessions: 1 to 753 more, and 17,998 more in `sub-vgm101_ses-20251003T155838`, whose video runs 120 s beside 80 s of acquisition. It wrote fewer in 4 sessions, down to 10,529 frames for 18,000 pulses. The pose timestamps are the pulse times while both exist. Past the last pulse they run on at intervals that differ by session, from 3.339 ms to 6.678 ms, where the pulses are 3.30 or 3.34 ms apart. | 18 of 138 | How were the times past the last pulse set? The video frame times follow the pose timestamps, so the two agree whatever the answer. |
| The second analog channel is described as "None". In 96 files it follows the thermistor channel (correlation above 0.7), in 12 files (`msn06`, `msn07`) it is flat, and one file of `vg06` lies between. | 109 | What is the second channel where it carries signal? Drop it where it is flat. |
| The thermistor channel is flat (under 0.05 V between its 1st and 99th percentiles). | 26: `vg04`, `vgc00`, `vgc01`, `vgm100`, `vgm101` | These mice seem to have no thermistor. Drop the channel, or say so in its description. |
| The third digital channel ("miniscope (unused)") never changes. | 89 of 89 that have it | Drop it. |
| `unit` is `V` for the boolean `DigitalInput`, and for a thermistor signal the paper plots in millivolts. Stored breaths span 1 to 3 V. | 179 | State the amplifier gain, or store millivolts at the sensor. |
| Subject ages run from `P2M` to `P24M`, that is 2 to 24 months. The paper gives 9 to 24 weeks. | 533 | Most ages look like weeks written as months (`P9M` to `P24M`), and those of the cohorts recorded from late 2025 like months (`P2M` to `P4M`). Confirm, and write weeks as `P9W`. |
| No genotype or strain, though 12 subjects are VGAT-ChR2 mice or their littermates. | 533 | Add `genotype` and `strain`. |
| The condition of a session is only in the free text of `identifier`: cohort, day, and for some cohorts the food or "Methimazole". The food is named in 105 files, and 93 of them, of three mice, now have it in a trial. | 533 | Give the food, the treatment, the day and the experiment of every session, so that each can have a trial. |
| The legend of Fig. 5D says its six mice had pellets for three days and then seeds. The identifiers of `ADPTM01` to `ADPTM03` say seeds on days 1 to 3 and pellets on days 4 to 6, and those of `ADPTM04` to `ADPTM06` name no food. The text says the order was also reversed. | 166 | Which mice had which order? `ADPTM04` to `ADPTM06` were given no trial, since their food would be a guess. |
| The food-handling window is known for 182 of the 492 videos, from the authors' Zenodo deposit, and none of the food-novelty videos is among them. Food sniffs cannot be estimated without it. | 311 without | Deposit the windows of the other videos, or the food sniffs themselves. |
| The parameters and the curation behind the authors' food sniffs are not recorded. The published code with its example parameters finds 327 of the 1,093 events of their event files. | 148 with events of the authors | Record how the events of the paper were chosen, so that the estimates can be made to follow them. |
| Other annotations are still missing: foraging and rearing epochs (the deposit has 151, scored by eye for Fig. 4), breath starts, the time of food delivery and first grab, rejection of a food ball. | 533 | Add them as `TimeIntervals` and event tables. |
| Among the 182 videos matched to the authors' tables, the `identifier` of 11 files lost the last digits of its time stamp, and that of 3 files names a different day. | 14 | Restore them from the video names. |
| No optogenetic metadata: site, wavelength, power, the device, the virus. The files now tabulate when the laser fired, and nothing about the light. | 87 with laser pulses | Add a `Device`, an `OptogeneticStimulusSite` for each session's site and an `OptogeneticSeries`. The paper gives the laser (470 nm, 7.5 mW at the fibre tip) but not the site of each session. |
| `vgc02` and `vgm102` have no `DigitalInput`, so their photostimulation times are unknown. | 8 | Add the acquisition channels. |
| The olfactory bulb files have no pose estimation and no video. | 41 | Add them, or say that none were recorded. |
| The `ImageSeries` has an empty `data` of shape (0, 0, 0), unit `unknown`, and no device. Its name and description still end in `_avi_videos`. | 492 | Link the camera, and name the series for what it holds. |
| `PoseEstimation.dimensions` is 0 by 0. | 471 of 492 | 480 by 480. |
| `reference_frame` says the origin is the bottom left corner. DeepLabCut measures from the top left. On a frame of `sub-msn04_ses-20230718T142003` with the mouse at the bottom of the image, the keypoints land on it when measured from the top left, and on empty background when measured from the bottom left. | 492 | Correct it. |
| The pose is in pixels of a camera that follows the mouse. No scale and no camera position are stored. | 492 | Store the scale (the paper implies about 0.054 mm per pixel) and, if logged, the stage position. |
| Pose and video timestamps of the files without acquisition channels start at 0 at exactly 300 Hz. | 354 | Fine if no acquisition clock exists for them. Say so. |
| Session metadata is empty: experimenter, institution, lab, experiment description, keywords, related publications. | 533 | Fill them, with the paper's DOI in `related_publications`. |
| File names end in `_image.nwb` though the files hold behaviour and pose, and the 41 olfactory bulb files have no suffix. | 533 | Name by content, for example `_behavior.nwb`. |
| The Dandiset's own metadata has one contributor, no keywords, no related resource for the paper or the code, and no funding award numbers. It has never been published, so it has no DOI. | Dandiset | Add the authors, awards R34DA059723 and R37NS061963, the paper (10.1126/sciadv.aed3610) and the Zenodo record, then publish a version. |

## Where the earlier review stands

| Point of [bbqs-ash#22](https://github.com/brain-bbqs/bbqs-ash/issues/22) | Now |
| --- | --- |
| (1) Pose and acquisition data on different clocks in one file. | Resolved where both exist: in all 138 such files the pose timestamps are the falling edges of the camera exposure TTL, to within one sample of the acquisition clock, and the video frames now carry the same timestamps. |
| (2) An unused second analog channel is stored. | Open, and not as described: the channel is flat in 12 files and carries signal in 96. |
| (3) The last two digital channels are always zero. | Partly open: the second is the laser trigger and carries pulses in 87 files. The third is always zero. |
| (4) The video is split over several external files. | Resolved: one MP4 per session, named by a relative path that resolves on any system. |
| (5) The camera moves, so pose coordinates are relative to each frame. | Open. Nothing stored relates the pose to the arena. |
