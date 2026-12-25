"""The analyses behind the paper's claims, each a function of detected events so that capsules stay short."""

import numpy
import scipy.stats

from . import kinematics, statistics


def nearest(times: numpy.ndarray, /, *, to: numpy.ndarray) -> numpy.ndarray:
    """For each of ``times``, the index of the nearest of the sorted ``to``."""
    right = numpy.clip(numpy.searchsorted(to, times), 1, len(to) - 1)
    left = right - 1
    index = numpy.where(numpy.abs(times - to[left]) <= numpy.abs(to[right] - times), left, right)
    return index


def latencies(*, sniff_times: numpy.ndarray, inspiration_starts: numpy.ndarray) -> numpy.ndarray:
    """Seconds from the start of the closest inspiration to each minimum of the hand-nose distance."""
    if len(sniff_times) == 0 or len(inspiration_starts) < 2:
        return numpy.empty(0)
    index = nearest(sniff_times, to=inspiration_starts)
    delay = sniff_times - inspiration_starts[index]
    return delay


def weighted_quantile(values: numpy.ndarray, /, *, weights: numpy.ndarray, quantile: float) -> float:
    order = numpy.argsort(values)
    cumulative = numpy.cumsum(weights[order]) / numpy.sum(weights)
    position = min(int(numpy.searchsorted(cumulative, quantile)), len(values) - 1)
    result = float(values[order][position])
    return result


def subject_averaged(values: numpy.ndarray, /, *, subjects: numpy.ndarray) -> tuple[float, float]:
    """The median and median absolute deviation of the distribution that averages the subjects' distributions.

    The paper reports both from "the overall average distribution", in which each mouse counts once however many
    events it contributed. Weighting each event by one over its mouse's number of events gives that distribution.
    """
    names, inverse, counts = numpy.unique(subjects, return_inverse=True, return_counts=True)
    weights = 1.0 / counts[inverse]
    median = weighted_quantile(values, weights=weights, quantile=0.5)
    deviation = weighted_quantile(numpy.abs(values - median), weights=weights, quantile=0.5)
    return median, deviation


def per_subject(values: numpy.ndarray, /, *, subjects: numpy.ndarray) -> dict[str, dict]:
    """The number of values of each subject with their median and median absolute deviation."""
    summary = {}
    for subject in numpy.unique(subjects):
        chosen = values[subjects == subject]
        median, deviation = statistics.median_and_deviation(chosen)
        summary[str(subject)] = {"n": int(len(chosen)), "median": median, "mad": deviation}
    return summary


def sham_deviations(
    *, sniff_times: list[numpy.ndarray], inspiration_starts: list[numpy.ndarray], repeats: int, seed: int
) -> numpy.ndarray:
    """The median absolute deviation of the latency when each sniff is moved at random within its breathing cycle.

    As in the paper's "Analyses of timing and phase locking": each observed event is replaced by a time drawn
    uniformly from the breathing cycle in which it happened, and its latency to the closest inspiration is taken.
    ``sniff_times`` and ``inspiration_starts`` hold one array per session.
    """
    generator = numpy.random.default_rng(seed)
    starts, lengths = [], []
    for events, inspirations in zip(sniff_times, inspiration_starts):
        if len(events) == 0 or len(inspirations) < 2:
            continue
        cycle = numpy.searchsorted(inspirations, events, side="right") - 1
        inside = (cycle >= 0) & (cycle < len(inspirations) - 1)
        starts.append(inspirations[cycle[inside]])
        lengths.append(inspirations[cycle[inside] + 1] - inspirations[cycle[inside]])
    starts, lengths = numpy.concatenate(starts), numpy.concatenate(lengths)
    deviations = numpy.empty(repeats)
    for repeat in range(repeats):
        offset = generator.uniform(0, 1, len(lengths)) * lengths
        delay = numpy.where(offset <= lengths / 2, offset, offset - lengths)
        deviations[repeat] = statistics.median_absolute_deviation(delay)
    return deviations


def reset_coordinates(
    *, sniff_times: numpy.ndarray, inspiration_starts: numpy.ndarray, cycles: tuple[int, ...] = (-2, -1, 0, 1, 2)
) -> tuple[numpy.ndarray, numpy.ndarray]:
    """The phase of each sniff and its cophase to the inspirations around it, normalised by the session's cycle.

    After Paydarfar et al., as the paper adapts it: the zeroth inspiration is the one closest to the sniff. The
    phase is the time from the inspiration before the zeroth to the sniff. The cophase of cycle ``c`` is the time
    from the sniff to the inspiration ``c`` after the zeroth one, so that cycle -1 is the inspiration the phase is
    measured from, and its cophase is minus the phase by definition. Both are divided by the median interval
    between inspirations in the session. Returns the phases and one column of cophases per cycle.
    """
    period = float(numpy.median(numpy.diff(inspiration_starts)))
    zeroth = nearest(sniff_times, to=inspiration_starts)
    lowest, highest = zeroth + min(cycles), zeroth + max(cycles)
    inside = (lowest >= 0) & (highest < len(inspiration_starts))
    zeroth, events = zeroth[inside], sniff_times[inside]
    phase = (events - inspiration_starts[zeroth - 1]) / period
    cophase = numpy.stack([(inspiration_starts[zeroth + cycle] - events) / period for cycle in cycles], axis=1)
    return phase, cophase


def head_and_hand(*, pose: dict, frame: int, rate: float) -> dict | None:
    """The movement of the nose and of the hands along the snout's midline around one sniff.

    As in the paper's Methods: the midline is the line through the philtrum keypoints, the traces span 250 ms on
    either side of the minimum of the hand-nose distance, and each is smoothed with a 30 ms running average. The
    head trace is measured from its maximum over that span and the hand trace from its minimum. The extremum of
    each movement, the head's trough and the hands' peak, is taken within 100 ms of the minimum of the hand-nose
    distance, so that it belongs to this sniff. The head's amplitude is then how far the nose moved towards the
    hands, and the hands' amplitude how far they moved towards the nose.
    """
    half = int(round(0.250 * rate))
    near = int(round(0.100 * rate))
    window = int(round(0.030 * rate)) | 1
    span = slice(frame - half, frame + half + 1)
    if frame - half < 0 or frame + half + 1 > len(pose[kinematics.NOSE]):
        return None
    rostral, caudal = pose[kinematics.MIDLINE[0]][span], pose[kinematics.MIDLINE[1]][span]
    axis = numpy.nanmedian(rostral - caudal, axis=0)
    axis = axis / numpy.hypot(*axis)
    origin = numpy.nanmedian(caudal, axis=0)
    hands = kinematics.hand_position(pose)[span]
    kernel = numpy.ones(window) / window
    head = numpy.convolve((pose[kinematics.NOSE][span] - origin) @ axis, kernel, mode="same")
    hand = numpy.convolve((hands - origin) @ axis, kernel, mode="same")
    inner = slice(window, len(head) - window)
    head, hand = head[inner], hand[inner]
    centre = half - window
    local = slice(centre - near, centre + near + 1)
    head_trough = centre - near + int(numpy.argmin(head[local]))
    hand_peak = centre - near + int(numpy.argmax(hand[local]))
    head_amplitude = (head.max() - head[head_trough]) * kinematics.MILLIMETRES_PER_PIXEL
    hand_amplitude = (hand[hand_peak] - hand.min()) * kinematics.MILLIMETRES_PER_PIXEL
    result = {
        "head_mm": float(head_amplitude),
        "hand_mm": float(hand_amplitude),
        "hand_share": float(hand_amplitude / (hand_amplitude + head_amplitude)),
        "head_time_s": float((head_trough - centre) / rate),
        "hand_time_s": float((hand_peak - centre) / rate),
    }
    return result


def laser_trains(laser: numpy.ndarray, /, *, rate: float, gap: float = 0.5) -> list[tuple[float, float]]:
    """The start and end, in seconds, of each train of laser pulses, trains being pulses less than ``gap`` apart."""
    edges = numpy.diff(laser.astype(numpy.int8))
    rises, falls = numpy.flatnonzero(edges == 1) + 1, numpy.flatnonzero(edges == -1) + 1
    if len(rises) == 0:
        return []
    falls = falls[falls > rises[0]]
    count = min(len(rises), len(falls))
    rises, falls = rises[:count] / rate, falls[:count] / rate
    breaks = numpy.flatnonzero(numpy.diff(rises) > gap)
    first = numpy.concatenate([[0], breaks + 1])
    last = numpy.concatenate([breaks, [count - 1]])
    trains = [(float(rises[start]), float(falls[stop])) for start, stop in zip(first, last)]
    return trains


def signed_rank(first: numpy.ndarray, second: numpy.ndarray, /) -> dict:
    """The two-sided Wilcoxon signed-rank test of paired values, as the paper reports it (W and P)."""
    result = scipy.stats.wilcoxon(first, second)
    summary = {
        "name": "Wilcoxon signed-rank test, two-sided",
        "W": float(result.statistic),
        "p": float(result.pvalue),
        "n": len(first),
    }
    return summary


def curated_trains(trains: list[tuple[float, float]], /, *, window: tuple[float, float]) -> list[tuple[float, float]]:
    """The trains the published notebook keeps: at least 4 s from their neighbours and 2 s inside the window."""
    starts = numpy.array([train[0] for train in trains])
    close = numpy.zeros(len(trains), dtype=bool)
    if len(trains) > 1:
        short = numpy.diff(starts) < 4
        close[:-1] |= short
        close[1:] |= short
    kept = [
        train
        for train, crowded in zip(trains, close)
        if not crowded and train[0] >= window[0] + 2 and train[1] <= window[1] - 2
    ]
    return kept


def train_rates(*, sniff_times: numpy.ndarray, trains: list[tuple[float, float]]) -> list[dict]:
    """Food sniffs per minute during each 2 s train, and averaged over the 2 s before and the 2 s after it.

    As in the published ``fig5.ipynb``: counts in the 2 s before the train's start, the 2 s from it and the 2 s
    after those, each times 30.
    """
    rates = []
    for start, _ in trains:
        before = int(((sniff_times >= start - 2) & (sniff_times < start)).sum()) * 30
        during = int(((sniff_times >= start) & (sniff_times < start + 2)).sum()) * 30
        after = int(((sniff_times >= start + 2) & (sniff_times < start + 4)).sum()) * 30
        rates.append({"on": during, "off": (before + after) / 2})
    return rates
