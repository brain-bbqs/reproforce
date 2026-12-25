# Packaging review of EMBER Dandiset 000463

[Dandiset 000463](https://dandi.emberarchive.org/dandiset/000463/draft), "Mouse food sniff", holds the data of Gao et al. (2026).
This directory records what its 533 NWB files hold as of the draft pinned in `assets.tsv`, and prepares the corrections that need no decision from the authors.
It follows up the review in [brain-bbqs/bbqs-ash#22](https://github.com/brain-bbqs/bbqs-ash/issues/22).

- `audit.py` pins every NWB asset in `assets.tsv` and writes `audit.tsv`, one row per file. Every count below comes from that table.
- `repackage.py` rewrites one file with the corrections of the first table below, and changes nothing else.
- `backup_videos.py` keeps the original videos in EMBER Dandiset 000696, and `reencode_videos.py` combines a session's video segments into one efficiently encoded video. See "Videos" below.

No NWB file has been replaced in the archive.
The Dandiset is still a draft with no published version, so a capsule under `../capsules/` pins assets by their SHA-256, and must be pinned again after the files are replaced.

## What the Dandiset holds

| Subjects | Files | Thermistor and TTL channels | Pose estimation | Videos |
| --- | --- | --- | --- | --- |
| `msn01` to `msn07` (6 mice) | 81 | yes | yes, on the acquisition clock | external |
| `emg00` to `emg02` | 9 | yes | yes, on the acquisition clock | external |
| `vg02` to `vg07` (M2 silencing) | 26 | yes, with laser | yes, on the acquisition clock | external |
| `vgc00`, `vgc01`, `vgm100`, `vgm101` | 22 | yes, with laser | yes, on the acquisition clock | external |
| `vgc02`, `vgm102` | 8 | no | yes, from frame 0 at 300 Hz | external |
| `obchr03` to `obchr05`, `obgfp02` to `obgfp05` | 41 | yes, with laser | no | none |
| `ADPTM`, `mpn`, `CC`, `m26`, `RF` subjects (24 mice) | 346 | no | yes, from frame 0 at 300 Hz | external |

The videos take 3.2 TB of the Dandiset's 3.3 TB, and the NWB files 13.6 GB.

## Corrections `repackage.py` makes

| Problem | Files | Correction |
| --- | --- | --- |
| `AnalogInput.data` is stored as channels by time. NWB puts time first. | 109 of 179 (the other 70 hold one channel and no channel axis) | Transposed. |
| `DigitalInput.data` is stored as channels by time. | 179 of 179 | Transposed. |
| The descriptions of both number "rows", and that of `DigitalInput` names two channels "Row 2". | 179 | "Column 1" to "Column 3". |
| Neither array is chunked or compressed. | 179 | Chunked, gzip. A 89 MB file becomes 67 MB. |
| `external_file` paths of the `ImageSeries` use backslashes, so they resolve only on Windows. | 440 of 492 | Forward slashes. |

Checked on one file of each layout:
the corrected file has the same HDF5 tree and the same NWB object IDs, its arrays equal the originals transposed, `pynwb.validate` reports no error, NWB Inspector no longer reports `check_data_orientation` or missing compression, and the capsules detect the same breaths and food sniffs in it.
`foodsniff.nwb.time_first` reads either layout, so the capsules run on the Dandiset before and after the correction.

To correct every file:

```bash
PYTHONPATH=gao-shepherd-2026/code python gao-shepherd-2026/dandiset-000463/audit.py
```

```bash
python gao-shepherd-2026/dandiset-000463/repackage.py path/to/in.nwb path/to/out.nwb
```

## Videos

The videos are raw I420 frames, 480 by 480, in AVI segments of 3,106 frames: 2,839 files, 3.246 TB, about 6 GB for a session of one minute.
Their container claims 60 frames a second, where the camera ran at 300.

**The originals are kept in [EMBER Dandiset 000696](https://dandi.emberarchive.org/dandiset/000696/draft).**
`backup_videos.py` registered each of the 2,839 files there, at the same path and holding the same blob.
The archive stores a file once by its checksum, so this moved no data, and it is what uploading the files again would have done.
A blob stays for as long as one asset holds it, so the originals stay downloadable from 000696 once 000463 drops them.

**`reencode_videos.py` writes one MP4 for a session**: H.264 High profile, 4:2:0, constant rate factor 13, 300 frames a second, a key frame every 300 frames, and the index at the start of the file so that it plays as it streams.
It checks each segment against its SHA-256, checks that the MP4 holds as many frames as the segments together, refuses a session whose segments 000696 does not hold, and rewrites the NWB file so that its `ImageSeries` names the MP4 from frame 0, with one timestamp per frame where the file holds acquisition timestamps.

On one session (`sub-ADPTM01_ses-20250304T113331`, 18,000 frames, 6.22 GB of segments):

| Encoding | Size | Smaller by | PSNR (mean, worst frame) | SSIM |
| --- | --- | --- | --- | --- |
| H.264, lossless | 1,048 MB | 6 times | identical | 1 |
| H.264, constant rate factor 10 | 67.5 MB | 92 times | 46.3 dB, 43.5 dB | 0.978 |
| **H.264, constant rate factor 13** | **28.4 MB** | **219 times** | **45.8 dB, 42.7 dB** | **0.976** |
| H.264, constant rate factor 16 | 14.6 MB | 425 times | 45.5 dB, 41.8 dB | 0.975 |
| H.264, constant rate factor 20 | 7.4 MB | 837 times | 44.9 dB, 40.4 dB | 0.973 |

The frames are dark and noisy, and what a lossy encoding loses first is that noise, which is why the lossless file stays large and the others differ little from each other.
At constant rate factor 13 the 492 sessions would take about 15 GB in place of 3.2 TB.
A session takes about three minutes to download, encode and check on four cores, so about a day for all of them.

That one MP4 has been added to 000463 beside its segments, as an example to look at: `sub-ADPTM01/sub-ADPTM01_ses-20250304T113331_image/18de391a-9453-43c8-ab6d-88bda4acdb6a_external_file_0.mp4`.
Nothing else in 000463 has changed: no segment has been removed and no NWB file replaced.

To do the same for a session, and then to replace its NWB file and remove its segments:

```bash
python gao-shepherd-2026/dandiset-000463/reencode_videos.py sub-X/sub-X_ses-Y_image --work /scratch/videos
```

```bash
python gao-shepherd-2026/dandiset-000463/reencode_videos.py sub-X/sub-X_ses-Y_image --work /scratch/videos --replace
```

## What needs the authors

These change what the files say, so they are listed and not applied.

| Finding | Files | Question or proposal |
| --- | --- | --- |
| The second analog channel is described as "None". In 96 files it follows the thermistor channel (correlation above 0.7), in 12 files (`msn06`, `msn07`) it is flat, and one file of `vg06` lies between. | 109 | What is the second channel where it carries signal? Drop it where it is flat. |
| The thermistor channel is flat (under 0.05 V between its 1st and 99th percentiles). | 26: `vg04`, `vgc00`, `vgc01`, `vgm100`, `vgm101` | These mice seem to have no thermistor. Drop the channel, or say so in its description. |
| The third digital channel ("miniscope (unused)") never changes. | 89 of 89 that have it | Drop it. |
| `unit` is `V` for the boolean `DigitalInput`, and for a thermistor signal the paper plots in millivolts. Stored breaths span 1 to 3 V. | 179 | State the amplifier gain, or store millivolts at the sensor. |
| Subject ages run from `P2M` to `P24M`, that is 2 to 24 months. The paper gives 9 to 24 weeks. | 533 | Most ages look like weeks written as months (`P9M` to `P24M`), and those of the cohorts recorded from late 2025 like months (`P2M` to `P4M`). Confirm, and write weeks as `P9W`. |
| No genotype or strain, though 12 subjects are VGAT-ChR2 mice or their littermates. | 533 | Add `genotype` and `strain`. |
| The condition of a session is only in the free text of `identifier`: cohort, day, and for some cohorts the food or "Methimazole". The food is named in 105 files. | 533 | Add the food, the treatment, the day and the experiment as fields, for example in `lab_meta_data` or a trials table. |
| No behavioural annotation: the food-handling window of each video, the food in hand, foraging and rearing epochs, food-sniff times, breath starts, time of food delivery and first grab, rejection of a food ball. | 533 | Add them as `TimeIntervals` and event tables. No claim can be tested without the food-handling windows, which exist only as pickles in the authors' Zenodo deposit, for 182 of the 492 videos (`../annotations/`). |
| Among the 182 videos matched to the authors' tables, the `identifier` of 11 files lost the last digits of its time stamp, and that of 3 files names a different day. | 14 | Restore them from the video names. |
| No optogenetic metadata: site, wavelength, power, the device, the virus. The laser is one boolean channel. | 87 with laser pulses | Add `OptogeneticStimulusSite` and an `OptogeneticSeries`, or an intervals table of the trains. |
| `vgc02` and `vgm102` have no `DigitalInput`, so their photostimulation times are unknown. | 8 | Add the acquisition channels. |
| The olfactory bulb files have no pose estimation and no video. | 41 | Add them, or say that none were recorded. |
| The `ImageSeries` gives one timestamp per video file, not per frame, has an empty `data` of shape (0, 0, 0), unit `unknown`, and no device. Six or more AVI segments stand for one video. | 492 | Give `starting_time` and `rate`, or per-frame timestamps, and link the camera. One contiguous file per session would be simpler to read, as the earlier review notes. |
| `PoseEstimation.dimensions` is 0 by 0. | 471 of 492 | 480 by 480. |
| `reference_frame` says the origin is the bottom left corner. DeepLabCut measures from the top left. | 492 | Confirm and correct. |
| The pose is in pixels of a camera that follows the mouse. No scale and no camera position are stored. | 492 | Store the scale (the paper implies about 0.054 mm per pixel) and, if logged, the stage position. |
| Pose timestamps of the files without acquisition channels start at 0 at exactly 300 Hz. | 354 | Fine if no acquisition clock exists for them. Say so. |
| Session metadata is empty: experimenter, institution, lab, experiment description, keywords, related publications. | 533 | Fill them, with the paper's DOI in `related_publications`. |
| File names end in `_image.nwb` though the files hold behaviour and pose, and the 41 olfactory bulb files have no suffix. | 533 | Name by content, for example `_behavior.nwb`. |
| The Dandiset's own metadata has one contributor, no keywords, no related resource for the paper or the code, and no funding award numbers. It has never been published, so it has no DOI. | Dandiset | Add the authors, awards R34DA059723 and R37NS061963, the paper (10.1126/sciadv.aed3610) and the Zenodo record, then publish a version. |

## Where the earlier review stands

| Point of [bbqs-ash#22](https://github.com/brain-bbqs/bbqs-ash/issues/22) | Now |
| --- | --- |
| (1) Pose and acquisition data on different clocks in one file. | Resolved where both exist: in all 138 such files the pose timestamps are the falling edges of the camera exposure TTL, to within one sample of the acquisition clock. |
| (2) An unused second analog channel is stored. | Open, and not as described: the channel is flat in 12 files and carries signal in 96. |
| (3) The last two digital channels are always zero. | Partly open: the second is the laser trigger and carries pulses in 87 files. The third is always zero. |
| (4) The video is split over several external files. | Open, and the paths to them are Windows paths in 440 files. |
| (5) The camera moves, so pose coordinates are relative to each frame. | Open. Nothing stored relates the pose to the arena. |
