"""Food sniffs from the tracked keypoints, as the authors' published code detects them.

This follows ``analysis_main_pipline_example.ipynb`` and ``sniff_analysis.py`` of the paper's Zenodo record
(10.5281/zenodo.18634310, CC-BY-4.0), which differ from the paper's Methods in ways that matter:

- the hands are the keypoints ``L3b``, ``L4b``, ``R3b`` and ``R4b``;
- a frame is trusted when the nose's likelihood is above 0.95 and that of any of the four hand keypoints is above
  0.8, where the Methods say 0.99, and the distance is interpolated over the other frames, not dropped;
- detection runs only inside a food-handling window that the authors set by hand for each video;
- the baseline that dips are measured against is the distance smoothed twice with a 200-frame Hann window;
- the amplitude of a dip is measured from the lowest 2 s running mean of the distance in the window;
- the time of a food sniff is the frame before the first local minimum of the dip, since the published refinement
  indexes the change of sign of the first difference. That is 3.3 ms before the minimum itself.

The keypoints of the Dandiset are N0 to N5 on the snout and, for each hand, two joints of four digits, L1a to L4b and
R1a to R4b, in the order the authors' code indexes them.
"""

import dataclasses

import numpy
import scipy.ndimage
import scipy.signal

NOSE = "N0"
LEFT_HAND = ("L3b", "L4b")
RIGHT_HAND = ("R3b", "R4b")
HAND_KEYPOINTS = LEFT_HAND + RIGHT_HAND
MIDLINE = ("N3", "N5")
NOSE_LIKELIHOOD = 0.95
HAND_LIKELIHOOD = 0.8
# "13 pixels (~0.7 mm)" in the paper's Methods.
MILLIMETRES_PER_PIXEL = 0.7 / 13.0
SMOOTHING_FRAMES = 200
BASELINE_WINDOW_S = 2.0
ONSET_THRESHOLD_PX = 13.0
REFINE_OFFSET_S = -0.010
REFINE_WINDOW_S = 0.100
DEEPER_WINDOW_S = 0.030
DEEPER_BY_PX = 1.0
MINIMUM_AMPLITUDE_PX = 15.0
MINIMUM_INTERVAL_S = 0.015


@dataclasses.dataclass
class Sniffs:
    """One row per food sniff: when the hand-nose distance reached its minimum, and by how much it dipped."""

    time: numpy.ndarray
    frame: numpy.ndarray
    amplitude_mm: numpy.ndarray

    def __len__(self) -> int:
        return len(self.time)


def hand_position(pose: dict, /) -> numpy.ndarray:
    """The midpoint of the two hands, each the mean of its two tracked joints."""
    left = (pose[LEFT_HAND[0]] + pose[LEFT_HAND[1]]) / 2
    right = (pose[RIGHT_HAND[0]] + pose[RIGHT_HAND[1]]) / 2
    position = (left + right) / 2
    return position


def raw_distance(pose: dict, /) -> numpy.ndarray:
    """The distance in pixels from the nose tip to the midpoint of the two hands, whatever the likelihoods."""
    distance = numpy.linalg.norm(pose[NOSE] - hand_position(pose), axis=1)
    return distance


def trusted(confidence: dict, /) -> numpy.ndarray:
    """The frames in which the nose and at least one hand keypoint are tracked with the authors' likelihoods."""
    hands = numpy.max([confidence[keypoint] for keypoint in HAND_KEYPOINTS], axis=0)
    frames = (confidence[NOSE] > NOSE_LIKELIHOOD) & (hands > HAND_LIKELIHOOD)
    return frames


def hand_nose_distance(
    *, pose: dict, confidence: dict, times: numpy.ndarray, window: tuple[float, float]
) -> numpy.ndarray:
    """The hand-nose distance, interpolated inside the food-handling window over the frames that are not trusted."""
    distance = raw_distance(pose)
    inside = (times >= window[0]) & (times < window[1])
    good = inside & trusted(confidence)
    filled = distance.copy()
    if good.any():
        filled[inside] = numpy.interp(times[inside], times[good], distance[good])
    return filled


def smooth(values: numpy.ndarray, /, *, frames: int = SMOOTHING_FRAMES) -> numpy.ndarray:
    """The authors' ``signalsmooth``: a Hann window convolved forwards and then backwards."""
    kernel = scipy.signal.windows.hann(frames)
    forward = scipy.ndimage.convolve1d(values, kernel) / kernel.sum()
    backward = scipy.ndimage.convolve1d(forward[::-1], kernel) / kernel.sum()
    smoothed = backward[::-1]
    return smoothed


def lowest_running_mean(values: numpy.ndarray, /, *, samples: int) -> float:
    """The authors' ``baselinefinder``: the minimum of the running mean over ``samples``."""
    cumulative = numpy.cumsum(numpy.insert(values, 0, 0))
    means = (cumulative[samples:] - cumulative[:-samples]) / samples
    lowest = float(means.min()) if len(means) else float("nan")
    return lowest


def frame_rate(times: numpy.ndarray, /) -> float:
    rate = float(1.0 / numpy.median(numpy.diff(times)))
    return rate


def detect_sniffs(
    *, pose: dict, confidence: dict, times: numpy.ndarray, window: tuple[float, float], deeper: bool = False
) -> Sniffs:
    """Food sniffs inside one food-handling window, step for step as the published notebook finds them.

    The notebook goes on to move a food sniff to a minimum within the next 30 ms that is more than a pixel deeper.
    ``deeper`` applies that step. The food sniff times of the authors' table for Fig. 1 are those before it, so it
    is off unless asked for.
    """
    empty = Sniffs(time=numpy.empty(0), frame=numpy.empty(0, dtype=int), amplitude_mm=numpy.empty(0))
    distance = hand_nose_distance(pose=pose, confidence=confidence, times=times, window=window)
    inside = numpy.flatnonzero((times >= window[0]) & (times < window[1]))
    if len(inside) == 0:
        return empty
    relative = distance - smooth(distance)
    below = (relative < -ONSET_THRESHOLD_PX).astype(int)
    onsets = numpy.flatnonzero(numpy.diff(below) == 1)
    onsets = onsets[(times[onsets] > window[0]) & (times[onsets] < window[1])]
    samples = int(BASELINE_WINDOW_S * 300)
    holding = lowest_running_mean(raw_distance(pose)[inside[0] : inside[-1]], samples=samples)

    frames, depths = [], []
    for onset in onsets:
        start = times[onset] + REFINE_OFFSET_S
        span = numpy.flatnonzero((times >= start) & (times < start + REFINE_WINDOW_S))
        rising = (numpy.diff(distance[span]) > 0).astype(int)
        turns = numpy.flatnonzero(numpy.diff(rising) == 1)
        first = span[turns[0]] if len(turns) else span[-1]
        chosen = first
        if deeper:
            later = numpy.flatnonzero((times >= times[first]) & (times < times[first] + DEEPER_WINDOW_S))
            lowest = later[numpy.argmin(distance[later])]
            chosen = lowest if distance[first] - distance[lowest] > DEEPER_BY_PX else first
        frames.append(chosen)
        depths.append(holding - distance[first])
    frames, depths = numpy.asarray(frames, dtype=int), numpy.asarray(depths, dtype=float)
    keep = depths >= MINIMUM_AMPLITUDE_PX
    frames, depths = frames[keep], depths[keep]
    if len(frames) == 0:
        return empty
    apart = numpy.concatenate([[True], numpy.diff(times[frames]) >= MINIMUM_INTERVAL_S])
    frames, depths = frames[apart], depths[apart]
    sniffs = Sniffs(time=times[frames], frame=frames, amplitude_mm=depths * MILLIMETRES_PER_PIXEL)
    return sniffs


def tracked_window(*, confidence: dict, times: numpy.ndarray) -> tuple[float, float] | None:
    """The span from the first to the last trusted frame, for sessions the authors' tables give no window for."""
    frames = numpy.flatnonzero(trusted(confidence))
    if len(frames) < 2:
        return None
    window = (float(times[frames[0]]), float(times[frames[-1]]))
    return window
