# Claims of Gao et al. (2026) against EMBER Dandiset 000463

Written by `gao-shepherd-2026/code/summarize.py` from the capsules' `derivatives/claims.json` and `untested_claims.tsv`.
Do not edit it by hand.

| Outcome | Claims |
| --- | --- |
| reproduced | 30 |
| qualitatively reproduced | 9 |
| not reproduced | 8 |
| not testable | 15 |

| Capsule | Claim | Paper reports | Found here | Outcome |
| --- | --- | --- | --- | --- |
| [`fig1-food-sniff-sample`](capsules/fig1-food-sniff-sample/) | Six mice were recorded with a thermistor while handling food. | 6 mice | 6 | reproduced |
| [`fig1-food-sniff-sample`](capsules/fig1-food-sniff-sample/) | The mice contributed 15 to 155 events each, 57.3 on average. | 15 to 155, mean 57.3 | 9 to 115, mean 46.0 | qualitatively reproduced |
| [`fig1k-deposit-agreement`](capsules/fig1k-deposit-agreement/) | The mice contributed 15 to 155 events each, 57.3 on average. | 15 to 155, mean 57.3 | 15 to 155, mean 57.3 | reproduced |
| [`fig1k-deposit-agreement`](capsules/fig1k-deposit-agreement/) | The time difference is 3.4 +/- 3.2 ms, calculated as the mean +/- SD for n = 6 mice. | 3.4 ± 3.2 ms | 3.4 ± 3.2 ms | reproduced |
| [`fig1k-deposit-agreement`](capsules/fig1k-deposit-agreement/) | The median absolute deviation is 4.9 +/- 2.0 ms, as the mean +/- SD of individual mice. | 4.9 ± 2.0 ms | 4.9 ± 2.0 ms | reproduced |
| [`fig1k-deposit-agreement`](capsules/fig1k-deposit-agreement/) | The hand-nose distance around each published food sniff is the one the Dandiset's pose estimation gives. | All data and code needed to evaluate and reproduce the results are present in the paper, the Dandiset and the Zenodo deposit. | 325 of 344 | qualitatively reproduced |
| [`fig1k-deposit-agreement`](capsules/fig1k-deposit-agreement/) | The authors' published breath detection, run on the Dandiset, finds the inspiration start of each published food sniff. | All data and code needed to evaluate and reproduce the results are present in the paper, the Dandiset and the Zenodo deposit. | 337 of 344 | reproduced |
| [`fig1k-deposit-agreement`](capsules/fig1k-deposit-agreement/) | The authors' published food sniff detection, run on the Dandiset, finds each published food sniff. | All data and code needed to evaluate and reproduce the results are present in the paper, the Dandiset and the Zenodo deposit. | 131 of 344 | not reproduced |
| [`fig1k-latency-median`](capsules/fig1k-latency-median/) | Inspiration onset leads the minimum of the hand-nose distance by only ~3 ms: 2.7 ms, calculated as the median of the overall average distribution. | 2.7 ms | 3.9 ms | reproduced |
| [`fig1k-latency-median`](capsules/fig1k-latency-median/) | The time difference is 3.4 +/- 3.2 ms, calculated as the mean +/- SD for n = 6 mice. | 3.4 ± 3.2 ms | 4.3 ± 3.2 ms | reproduced |
| [`fig1k-latency-precision`](capsules/fig1k-latency-precision/) | The latency has a median absolute deviation of 6.2 ms, calculated from the overall average distribution. | 6.2 ms | 11.9 ms | qualitatively reproduced |
| [`fig1k-latency-precision`](capsules/fig1k-latency-precision/) | The median absolute deviation is 4.9 +/- 2.0 ms, as the mean +/- SD of individual mice. | 4.9 ± 2.0 ms | 13.8 ± 10.9 ms | qualitatively reproduced |
| [`fig1k-latency-precision`](capsules/fig1k-latency-precision/) | The latency is far more narrowly distributed than expected by chance. | far smaller than expected by chance | 10.7 ms against 32.8 ms | reproduced |
| [`fig2c-phase-locking-window`](capsules/fig2c-phase-locking-window/) | The phase-locking value is significantly higher than the shuffled data starting 26 +/- 7 ms before the event time. | -26 ± 7 ms | 57 ms before | not reproduced |
| [`fig2c-phase-locking-window`](capsules/fig2c-phase-locking-window/) | The phase-locking value stays significantly higher than the shuffled data until 160 +/- 7 ms after the event time. | 160 ± 7 ms | 17 ms after | not reproduced |
| [`fig2h-reset-slope`](capsules/fig2h-reset-slope/) | The slope of cophase on phase is -0.98 +/- 0.14 (median +/- m.a.d.) at cycle -2. | -0.98 ± 0.14 | -0.95 ± 0.13 | reproduced |
| [`fig2h-reset-slope`](capsules/fig2h-reset-slope/) | The slope of cophase on phase is -0.07 +/- 0.04 (median +/- m.a.d.) at cycle 0. | -0.07 ± 0.04 | -0.07 ± 0.04 | reproduced |
| [`fig2h-reset-slope`](capsules/fig2h-reset-slope/) | The slope of cophase on phase is -0.06 +/- 0.13 (median +/- m.a.d.) at cycle 1. | -0.06 ± 0.13 | -0.17 ± 0.07 | reproduced |
| [`fig2h-reset-slope`](capsules/fig2h-reset-slope/) | The slope of cophase on phase is -0.03 +/- 0.16 (median +/- m.a.d.) at cycle 2. | -0.03 ± 0.16 | -0.06 ± 0.14 | reproduced |
| [`fig2h-reset-slope`](capsules/fig2h-reset-slope/) | The slope changes from close to -1 to about 0 when the food sniff occurs (W = 0, P = 0.031). | W = 0, p = 0.031 | W = 0, P = 0.031 | reproduced |
| [`fig2i-reset-fit`](capsules/fig2i-reset-fit/) | The coefficient of determination is 0.54 +/- 0.2 (median +/- m.a.d.) at cycle -2. | 0.54 ± 0.2 | 0.71 ± 0.03 | qualitatively reproduced |
| [`fig2i-reset-fit`](capsules/fig2i-reset-fit/) | The coefficient of determination is 0.17 +/- 0.13 (median +/- m.a.d.) at cycle 0. | 0.17 ± 0.13 | 0.06 ± 0.04 | reproduced |
| [`fig2i-reset-fit`](capsules/fig2i-reset-fit/) | The coefficient of determination is 0.02 +/- 0.01 (median +/- m.a.d.) at cycle 1. | 0.02 ± 0.01 | 0.06 ± 0.02 | reproduced |
| [`fig2i-reset-fit`](capsules/fig2i-reset-fit/) | The coefficient of determination is 0.03 +/- 0.02 (median +/- m.a.d.) at cycle 2. | 0.03 ± 0.02 | 0.02 ± 0.02 | reproduced |
| [`fig2i-reset-fit`](capsules/fig2i-reset-fit/) | The coefficient of determination at cycle 0 is lower than two cycles before the food sniff (W = 0, P = 0.031). | W = 0, p = 0.031 | W = 0, P = 0.031 | reproduced |
| [`fig2i-reset-fit`](capsules/fig2i-reset-fit/) | The coefficient of determination at cycle 1 is lower than two cycles before the food sniff (W = 0, P = 0.031). | W = 0, p = 0.031 | W = 0, P = 0.031 | reproduced |
| [`fig2i-reset-fit`](capsules/fig2i-reset-fit/) | The coefficient of determination at cycle 2 is lower than two cycles before the food sniff (W = 0, P = 0.031). | W = 0, p = 0.031 | W = 0, P = 0.031 | reproduced |
| [`fig3e-head-hand-amplitude`](capsules/fig3e-head-hand-amplitude/) | The head travels 2.0 +/- 0.3 mm in a food sniff (mean +/- SD of medians, n = 4 mice). | 2.0 ± 0.3 mm | 2.2 ± 0.6 mm | reproduced |
| [`fig3e-head-hand-amplitude`](capsules/fig3e-head-hand-amplitude/) | The hands travel 1.0 +/- 0.2 mm in a food sniff (mean +/- SD of medians, n = 4 mice). | 1.0 ± 0.2 mm | 1.2 ± 0.3 mm | reproduced |
| [`fig3e-head-hand-amplitude`](capsules/fig3e-head-hand-amplitude/) | Movement amplitudes are larger for head than for hand trajectories (P = 0.018, t test). | p = 0.018 | t = 6.09, P = 0.002 | reproduced |
| [`fig3e-head-share`](capsules/fig3e-head-share/) | The head contributes 71 +/- 1 % of the trajectory during sniff events. | 71 ± 1 % | 63 ± 4 % | reproduced |
| [`fig3e-head-share`](capsules/fig3e-head-share/) | The hands contribute 29 +/- 1 % of the trajectory during sniff events. | 29 ± 1 % | 37 ± 4 % | reproduced |
| [`fig3f-head-hand-lag`](capsules/fig3f-head-hand-lag/) | The extremum of the head trajectory trails that of the hands by 15.2 +/- 9.4 ms (median +/- m.a.d.). | 15.2 ± 9.4 ms | 26.4 ± 33.0 ms | qualitatively reproduced |
| [`fig3f-head-hand-lag`](capsules/fig3f-head-hand-lag/) | The lag between the extrema of the head and hand trajectories has a median absolute deviation of 9.4 ms. | 9.4 ms | 33.0 ms | not reproduced |
| [`fig4b-handling-breathing-rate`](capsules/fig4b-handling-breathing-rate/) | During food handling, excluding food sniffs, the breathing cycle lasts 170 +/- 44 ms (median +/- m.a.d.). | 170 ± 44 ms | 171 ± 25 ms | reproduced |
| [`fig4b-handling-breathing-rate`](capsules/fig4b-handling-breathing-rate/) | During food handling, excluding food sniffs, the breathing rate is 5.9 +/- 1.8 Hz (median +/- m.a.d.). | 5.9 ± 1.8 Hz | 5.9 ± 0.8 Hz | reproduced |
| [`fig4d-sniff-inspiration-duration`](capsules/fig4d-sniff-inspiration-duration/) | The inspiratory phase of food sniffs lasts 37 +/- 6 ms (median +/- m.a.d.). | 37 ± 6 ms | 33 ± 5 ms | reproduced |
| [`fig4d-sniff-inspiration-duration`](capsules/fig4d-sniff-inspiration-duration/) | The inspiratory phase of other breaths during food handling lasts 45 +/- 8 ms. | 45 ± 8 ms | 46 ± 10 ms | reproduced |
| [`fig4d-sniff-inspiration-duration`](capsules/fig4d-sniff-inspiration-duration/) | The inspiratory phase is shorter for food sniffs than for other breaths during food handling (D = 0.46, P = 6e-12, KS test). | D = 0.46, p = 6e-12 | D = 0.48, P = 8.2e-56 | reproduced |
| [`fig4d-sniff-inspiration-duration`](capsules/fig4d-sniff-inspiration-duration/) | Expiratory durations are essentially identical for food sniffs and other breaths during food handling. | essentially identical | 105 ms against 138 ms, D = 0.32 | not reproduced |
| [`fig6j-m2-silencing`](capsules/fig6j-m2-silencing/) | The baseline rate, averaged 2 s before and after photostimulation, is 36.6 +/- 13.3 events/min (median +/- m.a.d., n = 6 mice). | 36.6 ± 13.3 events/min | 11.5 ± 7.7 events/min | not reproduced |
| [`fig6j-m2-silencing`](capsules/fig6j-m2-silencing/) | The rate during photostimulation is 4.2 +/- 2.3 events/min (median +/- m.a.d., n = 6 mice). | 4.2 ± 2.3 events/min | 4.1 ± 3.8 events/min | reproduced |
| [`fig6j-m2-silencing`](capsules/fig6j-m2-silencing/) | Food sniffs nearly cease during photostimulation of secondary motor cortex (W = 0, P = 0.031). | W = 0, p = 0.031 | W = 0, P = 0.062 | not reproduced |
| [`figs5-ob-stimulation`](capsules/figs5-ob-stimulation/) | In ChR2-injected mice (n = 3), photostimulation of the olfactory bulb evokes a transient increase in breathing rate. | transient increase in breathing rate | obchr03 +0.0 Hz (P = 0.783), obchr04 +1.1 Hz (P = 0.000), obchr05 +0.6 Hz (P = 0.130) | not reproduced |
| [`figs5-ob-stimulation`](capsules/figs5-ob-stimulation/) | In GFP-injected control mice (n = 3), trains of light pulses do not evoke any response. | no response | obgfp02 +0.2 Hz (P = 0.302), obgfp03 +0.2 Hz (P = 0.181), obgfp05 +0.0 Hz (P = 1.000) | qualitatively reproduced |
| [`figs6-silencing-controls`](capsules/figs6-silencing-controls/) | Photostimulation has no effect on food sniffs in littermate controls. | no effect | vgc00 6 to 11 events/min, vgc01 7 to 16 events/min | qualitatively reproduced |
| [`figs6-silencing-controls`](capsules/figs6-silencing-controls/) | Photostimulation has no effect on food sniffs in primary motor cortex. | no effect | vgm100 11 to 6 events/min, vgm101 5 to 5 events/min | qualitatively reproduced |
| none | Phase locking around randomly chosen non-food-sniff inspirations starts later than around food sniffs. | 67 ± 7 ms against 26 ms, P = 1e-4 | No capsule yet. The data are in the Dandiset, and the analysis needs the phase-locking onset of fig2c-phase-locking-window to be reproduced first. | not testable |
| none | Shuffled controls reject the nonresetting and nonindependent models and do not reject the resetting model. | Nonresetting P < 0.001; nonindependent slope P = 0.04, R2 P = 0.31; resetting slope P = 0.84, R2 P = 0.99 | No capsule yet. The data are in the Dandiset. | not testable |
| none | Foraging-related sniffing is sustained ~12 Hz breathing. | 11.6 ± 1.7 Hz, 86 ± 16 ms | The Dandiset holds no annotation of foraging epochs, which the paper identified by eye in the side-view videos. The authors' deposit holds the scoring of 26 videos (annotations/behaviour_epochs.tsv). No capsule uses it yet. | not testable |
| none | Rearing-related sniffing is ~10 Hz breathing. | 9.7 ± 1.1 Hz, 103 ± 19 ms | The Dandiset holds no annotation of rearing epochs, which the paper identified by eye in the side-view videos. The authors' deposit holds the scoring of 26 videos (annotations/behaviour_epochs.tsv). No capsule uses it yet. | not testable |
| none | Expirations of food sniffs are longer than those of rearing and foraging sniffs. | 105 ± 23 ms against 54 ± 14 ms (D = 0.49, P = 3.4e-10) and 63 ± 23 ms (D = 0.60, P = 1.2e-17) | The Dandiset holds no annotation of rearing or foraging epochs. The authors' deposit holds the scoring of 26 videos (annotations/behaviour_epochs.tsv). No capsule uses it yet. | not testable |
| none | Inspirations of food sniffs are as fast as those of rearing sniffs and only slightly longer than those of foraging sniffs. | 39 ± 3 ms (D = 0.27, P = 0.192) and 32 ± 3 ms (D = 0.66, P = 1e-11) | The Dandiset holds no annotation of rearing or foraging epochs. The authors' deposit holds the scoring of 26 videos (annotations/behaviour_epochs.tsv). No capsule uses it yet. | not testable |
| none | Food sniffs are more frequent with novel seeds than with familiar pellets. | 42.0 ± 4.6 against 9.6 ± 7.0 events/min, P = 0.031, n = 6 | The Dandiset does not say which sessions, or which mice, belong to this experiment, nor which food was given in a session. | not testable |
| none | Food sniffs are larger with novel seeds than with familiar pellets. | 2.8 ± 0.3 against 1.5 ± 0.2 mm, P = 0.031 | The Dandiset does not say which sessions belong to this experiment, nor which food was given in a session. | not testable |
| none | Food sniff rates are higher on the first day a food is given than two days later. | two-way repeated measures ANOVA, P = 0.007 | Neither the Dandiset nor the authors' deposit holds the food-handling windows of these videos, without which the published detection cannot be run on them. The deposit holds the count and duration it found for each video. | not testable |
| none | Food sniff rates are generally higher for seeds than pellets. | P = 0.017 | The identifiers name the food for three of the six mice only, and the authors' deposit holds no food-handling window for these videos, only the count and duration it found for each. | not testable |
| none | Mice sniff food-coated fecal balls more than control food balls. | 77.6 ± 14.8 against 6.0 ± 2.7 events/min, W = 0, P = 0.031, n = 6 | The Dandiset does not say which sessions hold fecal or control food balls. | not testable |
| none | Sniff rates rise shortly before a fecal ball is discarded. | 78.3 ± 19.5 against 57.3 ± 18.3 events/min, W = 0, P = 0.031, n = 6 | The Dandiset holds neither the food ball type nor the time of rejection. | not testable |
| none | Methimazole-treated mice take much longer to find food. | P = 0.031, n = 6 | The time from food delivery to the first grab was read from videos and is not in the Dandiset. | not testable |
| none | Food novelty raises food sniff rate and amplitude, methimazole does not change them, and the two do not interact. | Novelty P = 1.4e-4 and 1.0e-4; treatment P = 0.32 and 0.79; interaction P = 0.91 and 0.75 | The identifiers mark two of the six methimazole mice as treated and name the food in a few sessions only, and the control group is not identified. | not testable |
| none | Olfactory bulb photostimulation does not evoke food sniffs while mice handle food. | no number given | The olfactory bulb files hold no pose estimation and no video. | not testable |
