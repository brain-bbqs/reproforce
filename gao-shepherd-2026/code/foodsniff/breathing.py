"""Breaths from the intranasal thermistor, as the authors' published code detects them.

This follows ``extrema_detection`` and ``insp_exp_analysis`` of ``sniff_analysis.py`` in the paper's Zenodo record
(10.5281/zenodo.18634310, CC-BY-4.0), with the arguments of ``analysis_main_pipline_example.ipynb``. Against the
paper's Methods:

- the fine signal is the 100 Hz low-pass with a notch at 60 Hz, then smoothed with a 50-sample Hann window;
- an extremum of the 30 Hz signal is refined from 50 samples before it to 149 after, in samples at every rate;
- the notch is designed for 10 kHz at every rate, as in the published ``notch_filter``;
- the amplitude threshold is 0.05 of the stored unit, where the Methods say 0.5 mV;
- consecutive extrema closer in value than that are merged or removed rather than dropped one by one.

The stored voltage rises during the short phase of each breath. The published code calls its minima "High_temp"
and takes them as inspiration starts, and so does this module.
"""

import dataclasses

import numpy
import scipy.ndimage
import scipy.signal

COARSE_CUTOFF_HZ = 30.0
COARSE_ORDER = 4
FINE_CUTOFF_HZ = 100.0
FINE_ORDER = 5
NOTCH_HZ = 60.0
NOTCH_BANDWIDTH_HZ = 20.0
NOTCH_DESIGN_RATE_HZ = 10000.0
SMOOTHING_SAMPLES = 50
REFINE_BEFORE = 50
REFINE_SPAN = 200
MINIMUM_AMPLITUDE = 0.05
MAXIMUM_GAP_S = 0.5
PHASE_BAND_HZ = (1.0, 30.0)
PHASE_ORDER = 4
MAXIMUM, MINIMUM, REMOVED = 1, 0, 2


@dataclasses.dataclass
class Breaths:
    """One row per inspiration: its start, its end, and the expirations around it."""

    inspiration_start: numpy.ndarray
    expiration_start: numpy.ndarray
    inspiration_amplitude: numpy.ndarray
    inspiration_duration: numpy.ndarray
    expiration_duration: numpy.ndarray

    def __len__(self) -> int:
        return len(self.inspiration_start)


def low_pass(signal: numpy.ndarray, /, *, rate: float, cutoff: float, order: int) -> numpy.ndarray:
    numerator, denominator = scipy.signal.butter(order, cutoff, fs=rate, btype="low")
    filtered = scipy.signal.filtfilt(numerator, denominator, signal)
    return filtered


def fine_signal(signal: numpy.ndarray, /, *, rate: float) -> numpy.ndarray:
    """The 100 Hz low-pass followed by the published notch."""
    filtered = low_pass(signal, rate=rate, cutoff=FINE_CUTOFF_HZ, order=FINE_ORDER)
    numerator, denominator = scipy.signal.iirnotch(NOTCH_HZ, NOTCH_HZ / NOTCH_BANDWIDTH_HZ, fs=NOTCH_DESIGN_RATE_HZ)
    notched = scipy.signal.filtfilt(numerator, denominator, filtered)
    return notched


def smooth(values: numpy.ndarray, /, *, samples: int = SMOOTHING_SAMPLES) -> numpy.ndarray:
    kernel = scipy.signal.windows.hann(samples)
    forward = scipy.ndimage.convolve1d(values, kernel) / kernel.sum()
    backward = scipy.ndimage.convolve1d(forward[::-1], kernel) / kernel.sum()
    return backward[::-1]


def classify_extrema(*, fine: numpy.ndarray, coarse: numpy.ndarray, rate: float) -> tuple[numpy.ndarray, numpy.ndarray]:
    """The published ``extrema_detection``: the sample of every extremum and its type after the amplitude rule.

    Extrema alternate, starting with a maximum. Types are 1 for a kept maximum, 0 for a kept minimum, 2 for a
    removed extremum, and 3 or 4 for the minimum or maximum at either end of a pause longer than 0.5 s.
    """
    smoothed = smooth(fine)
    minima = scipy.signal.argrelextrema(coarse, numpy.less)[0]
    maxima = scipy.signal.argrelextrema(coarse, numpy.greater)[0]
    last = len(coarse) - (REFINE_SPAN - REFINE_BEFORE)
    maxima = maxima[(maxima >= REFINE_BEFORE) & (maxima <= last)]
    minima = minima[(minima >= REFINE_BEFORE) & (minima <= last)]
    if len(maxima) == 0:
        return numpy.empty(0, dtype=int), numpy.empty(0, dtype=int)
    minima = minima[minima > maxima[0]]
    pairs = min(len(maxima), len(minima))
    if pairs < 2:
        return numpy.empty(0, dtype=int), numpy.empty(0, dtype=int)
    maxima, minima = maxima[:pairs], minima[:pairs]
    offsets = numpy.arange(REFINE_SPAN) - REFINE_BEFORE
    maxima = maxima + numpy.argmax(smoothed[maxima[:, None] + offsets[None, :]], axis=1) - REFINE_BEFORE
    minima = minima + numpy.argmin(smoothed[minima[:, None] + offsets[None, :]], axis=1) - REFINE_BEFORE

    falls = smoothed[maxima] - smoothed[minima]
    rises = smoothed[maxima[1:]] - smoothed[minima[:-1]]
    steps = numpy.append(numpy.stack([falls[:-1], rises]).ravel("F"), falls[-1])
    large = numpy.concatenate([[1], (steps > MINIMUM_AMPLITUDE).astype(int), [1]])
    falling = numpy.flatnonzero(numpy.diff(large) == -1)
    rising = numpy.flatnonzero(numpy.diff(large) == 1)

    samples = numpy.stack([maxima, minima]).ravel("F")
    kinds = numpy.stack([numpy.ones(pairs, dtype=int), numpy.zeros(pairs, dtype=int)]).ravel("F")
    original = kinds.copy()
    values = fine[samples]
    for first, final in zip(falling, rising):
        if samples[final] - samples[first] <= rate * MAXIMUM_GAP_S:
            kinds[first : final + 1] = REMOVED
            if (final - first) % 2 == 0:
                if original[first - 1] == MINIMUM:
                    kinds[first + numpy.argmax(values[first : final + 1])] = MAXIMUM
                else:
                    kinds[first + numpy.argmin(values[first : final + 1])] = MINIMUM
        else:
            kinds[first + 1 : final] = REMOVED
            kinds[first] += 3
            kinds[final] += 3
    return samples, kinds


def detect_breaths(signal: numpy.ndarray, /, *, rate: float, window: tuple[float, float] | None = None) -> Breaths:
    """Inspirations within ``window``, or the whole recording, with times in seconds of the recording.

    As in the published ``insp_exp_analysis``, an inspiration runs from a kept minimum to the maximum that follows
    it, and an expiration from a kept maximum to the minimum that follows it. The filters run over the whole
    recording and the extrema are searched within the window, as in the published notebook.
    """
    fine = fine_signal(signal, rate=rate)
    coarse = low_pass(signal, rate=rate, cutoff=COARSE_CUTOFF_HZ, order=COARSE_ORDER)
    start = int(window[0] * rate) if window else 0
    stop = int(window[1] * rate) if window else len(signal)
    samples, kinds = classify_extrema(fine=fine[start:stop], coarse=coarse[start:stop], rate=rate)
    values = fine[start:stop][samples] if len(samples) else numpy.empty(0)

    troughs = numpy.flatnonzero(kinds == MINIMUM)[:-1]
    peaks_after = numpy.flatnonzero((kinds == MAXIMUM) | (kinds == MAXIMUM + 3))[1:]
    count = min(len(troughs), len(peaks_after))
    troughs, peaks_after = troughs[:count], peaks_after[:count]
    paired = samples[peaks_after] > samples[troughs]
    troughs, peaks_after = troughs[paired], peaks_after[paired]

    peaks = numpy.flatnonzero(kinds == MAXIMUM)
    troughs_after = numpy.flatnonzero((kinds == MINIMUM) | (kinds == MINIMUM + 3))
    expiration_end = dict(zip(samples[peaks[: len(troughs_after)]], samples[troughs_after[: len(peaks)]]))
    expiration = numpy.array(
        [(expiration_end.get(samples[peak], numpy.nan) - samples[peak]) / rate for peak in peaks_after], dtype=float
    )
    expiration[expiration <= 0] = numpy.nan
    breaths = Breaths(
        inspiration_start=(samples[troughs] + start) / rate,
        expiration_start=(samples[peaks_after] + start) / rate,
        inspiration_amplitude=values[peaks_after] - values[troughs],
        inspiration_duration=(samples[peaks_after] - samples[troughs]) / rate,
        expiration_duration=expiration,
    )
    return breaths


def instantaneous_phase(signal: numpy.ndarray, /, *, rate: float) -> numpy.ndarray:
    """The phase of the 1 to 30 Hz band from the Hilbert transform, which is -pi at the inspiration starts."""
    sos = scipy.signal.butter(PHASE_ORDER, PHASE_BAND_HZ, btype="band", fs=rate, output="sos")
    band = scipy.signal.sosfiltfilt(sos, signal)
    phase = numpy.angle(scipy.signal.hilbert(band))
    return phase
