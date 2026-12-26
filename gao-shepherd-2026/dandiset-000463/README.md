# Packaging review and repackaging of EMBER Dandiset 000463

[Dandiset 000463](https://dandi.emberarchive.org/dandiset/000463/draft), "Mouse food sniff", holds the data of Gao et al. (2026).
This directory records what its files held, what has been changed in the archive, how each change was checked, and what is left for the authors.
It follows up the review in [brain-bbqs/bbqs-ash#22](https://github.com/brain-bbqs/bbqs-ash/issues/22).

## What changed in the archive

In December 2026 every NWB file of 000463 was replaced and every video re-encoded.

| | Before | Now |
| --- | --- | --- |
| Assets of 000463 | 3,372: 533 NWB files and 2,839 AVI segments | 1,025: 533 NWB files and 492 MP4 videos |
| Size of 000463 | 3,259.7 GB | 41.8 GB |
| Videos | 3,246.0 GB, raw frames, 1 to 12 files a session | 31.25 GB, H.264, one file a session |
| NWB files | 13.64 GB | 10.55 GB |
| [Dandiset 000696](https://dandi.emberarchive.org/dandiset/000696/draft) | empty | every original file of 000463: the 533 NWB files and the 2,839 AVI segments, 3,259.7 GB |

Both Dandisets are drafts with no published version, and the archive reports both as valid.

**Every original file is kept in 000696**, at the path it had in 000463 and holding the same blob: the video segments, and the NWB files as they were before they were replaced.
The archive stores a file once by its checksum, so registering them there moved no data.
000696 is therefore 000463 as it was, and each original NWB file there names the segments beside it.
`assets_original.tsv` lists the asset ID, blob, SHA-256 and URL of each original NWB file.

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
| `file_create_date` has one more entry, the time of the rewrite. | 533 |

Nothing else changed: the HDF5 tree, the object IDs, every other dataset and every other attribute are the same.
`foodsniff.nwb.time_first` reads either layout, so the capsules run on the files before and after.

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

| Check | Result |
| --- | --- |
| Every original segment is an asset of 000696 before it leaves 000463. `reencode_videos.py` refuses a session otherwise. | 2,839 of 2,839, listed again after the run |
| Every original NWB file is an asset of 000696 with the blob, size and SHA-256 it had in 000463, and 000696 holds every segment it names at the path it names. | 533 of 533, naming 2,839 of 2,839 segments. Three downloaded from 000696 and checked against their SHA-256. |
| Each downloaded segment has the SHA-256 the archive records. | every segment, at encoding time |
| Each MP4 holds as many frames as its segments together. | 492 of 492, at encoding time |
| Each MP4, probed in the archive, is H.264 High, 4:2:0, 480 by 480, 300 frames a second, and holds as many frames as the session has pose rows. | 492 of 492 (`videos.tsv`), 8,911,940 frames |
| Each replaced NWB file equals its original apart from the changes of the table above. `compare_replaced.py` walks both HDF5 trees. | 533 of 533, over 64,548 datasets and 152,183 attributes (`replacement_check.tsv`) |
| Where the file holds acquisition timestamps, every video frame time equals the pose timestamp of that frame. | 138 of 138 |
| `pynwb.validate` reports no error. | 533 of 533 |
| The `ImageSeries` names one video, and the archive holds it at that path. No MP4 is left that no file names. | 492 of 492 |
| NWB Inspector, on one file of each of four layouts, before and after: `check_data_orientation` and `check_regular_timestamps` no longer fire. On one session laid out as in the archive, with the NWB file beside its video, only the missing session metadata listed below is reported. | 4 files, 1 session |
| The 15 capsules, pinned to the replaced files and run again, write the same tables, figures and claim outcomes, byte for byte. Only the asset IDs and checksums in `claims.jsonld` differ. | 15 of 15 |
| The first 60 frames of one session of each original layout, read by hand from the AVI bytes and compared with the same frames after encoding: the orientation is right, and the luma PSNR is 44.4 dB (I420), 45.7 dB (24-bit) and 47.9 dB (8-bit). | 3 sessions |
| The keypoints of a pose row, drawn on the same frame of the archived MP4, land on the mouse (`sub-msn04_ses-20230718T142003`). | 2 frames of 1 session |

What was not checked:

- **DeepLabCut was not run on the re-encoded videos.** The pose estimation in the NWB files was made on the originals. Whether the network gives the same keypoints on the MP4s is untested.
- The PSNR of the whole of each session was measured only for the session of the table above.
- The overlay shows that orientation and scale agree. It does not show that frames align one to one, since the mouse moves little over a few frames. That rests on the frame counts.

## The files and scripts here

| File | What it is |
| --- | --- |
| `assets_original.tsv`, `audit_original.tsv` | The NWB assets as they were, and the audit of them. The counts of the review below come from this audit. |
| `assets.tsv`, `audit.tsv` | The NWB assets as they are, and the same audit of them. |
| `replacement_check.tsv` | One row per NWB file: its checksums before and after, what was compared, and any unexpected difference. |
| `videos.tsv` | One row per session: its segments in 000696, its MP4 in 000463, their sizes, the frame count, the original layout. |
| `audit.py` | Pins every NWB asset in `assets.tsv` and writes `audit.tsv`. |
| `repackage.py` | Rewrites one NWB file with the changes of the table above, and changes nothing else. |
| `backup_videos.py` | Registers the videos of 000463 in 000696. |
| `backup_nwb.py` | Registers the original NWB files, listed in `assets_original.tsv`, in 000696. |
| `reencode_videos.py` | For one session: downloads and checks the segments, encodes the MP4, rewrites the NWB file, and with `--replace` uploads both and removes the segments. |
| `reencode_all.py` | Runs `reencode_videos.py --replace` over every session that still has segments. |
| `replace_nwb.py` | Replaces the NWB files that have no video. |
| `align_video_times.py` | Sets the video frame times of a replaced file to its pose timestamps. It repaired the one file written before `repackage.py` did so itself. |
| `compare_replaced.py`, `video_table.py` | Write `replacement_check.tsv` and `videos.tsv`. |
| `archive.py` | The calls to the archive the scripts share. |

The run took about 13 hours on four cores, three sessions at a time, and about four minutes a session.
To run it again on a Dandiset laid out the same way, from the repository root:

```bash
python gao-shepherd-2026/dandiset-000463/backup_videos.py
```

```bash
python gao-shepherd-2026/dandiset-000463/reencode_all.py --work /scratch/videos --log /scratch/reencode.jsonl --workers 3
```

```bash
python gao-shepherd-2026/dandiset-000463/replace_nwb.py --work /scratch/nwb
```

```bash
PYTHONPATH=gao-shepherd-2026/code python gao-shepherd-2026/dandiset-000463/audit.py
```

```bash
PYTHONPATH=gao-shepherd-2026/code python gao-shepherd-2026/dandiset-000463/compare_replaced.py
```

`compare_replaced.py` needs the original NWB files in the cache of `foodsniff.dandiset`, which `audit.py` fills when it runs before the replacement.

The original NWB files were registered in 000696 after they had been replaced, from the records the archive still kept of them:

```bash
python gao-shepherd-2026/dandiset-000463/backup_nwb.py
```

Registering them before the replacement, as for the videos, would not depend on the archive keeping those records.

The capsules under `../capsules/` pin assets by SHA-256, and were pinned again after the replacement.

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
| The description of `AnalogInput` names two channels where the file holds one, and that of `DigitalInput` three where it holds two. | 70, 90 | Describe the channels each file holds. |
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
