"""Analyses that more than one capsule runs."""

import numpy

from . import nwb, statistics


def consistency_table(figures: nwb.Figures, /) -> list[dict]:
    """One row per channel: where it is, and its temporal consistency in each condition."""
    rows = [
        {**electrode, **{condition: float(figures.consistency[condition][index]) for condition in nwb.CONDITIONS}}
        for index, electrode in enumerate(figures.electrodes)
    ]
    return rows


def consistency_difference(figures: nwb.Figures, /, *, condition: str) -> dict:
    """Temporal consistency of a condition against the control condition, over the 18 channels (Fig. 3d)."""
    values, control = figures.consistency[condition], figures.consistency["control"]
    subjects = figures.channel_subjects
    difference = values - control
    low, high = statistics.cluster_bootstrap(difference, blocks=subjects, random=statistics.generator(1))
    result = {
        "difference": float(difference.mean()),
        "ci_low": low,
        "ci_high": high,
        "p": statistics.block_permutation(values, control, blocks=subjects, random=statistics.generator()),
        "d": statistics.cohens_d(values, control),
        "d_control_sd": float(difference.mean() / numpy.std(control, ddof=1)),
        "d_paired": float(difference.mean() / numpy.std(difference, ddof=1)),
        "channels": len(difference),
        "channels_above_control": int(numpy.sum(difference > 0)),
    }
    return result


def summed_routes(figures: nwb.Figures, /, *, condition: str) -> numpy.ndarray:
    """The warped reconstruction of a condition, left route plus right route, as the authors' plot_Figure4.m sums it."""
    total = figures.reconstruction_warped[(condition, "left")] + figures.reconstruction_warped[(condition, "right")]
    return total


def route_correlogram(figures: nwb.Figures, /, *, condition: str) -> tuple[numpy.ndarray, numpy.ndarray]:
    """Cross-correlation of the -sine reconstruction with the -sine route structure, averaged over both routes.

    As in the authors' plot_Figure4.m: ``xcorr(..., 'coeff')`` of the second columns, the mean of left and right,
    with the lag in segments.
    """
    correlograms = []
    for direction in nwb.DIRECTIONS:
        lags, coefficients = statistics.cross_correlogram(
            figures.reconstruction_warped[(condition, direction)][:, 1], figures.route_model_warped[direction][:, 1]
        )
        correlograms.append(coefficients)
    mean = numpy.mean(correlograms, axis=0)
    return lags / figures.segment_samples, mean


def route_shift_null(figures: nwb.Figures, /, *, condition: str) -> numpy.ndarray:
    """The lag-0 value of ``route_correlogram`` at every circular shift of the reconstruction, shift 0 first."""
    nulls = [
        statistics.shift_null(
            figures.route_model_warped[direction][:, 1], figures.reconstruction_warped[(condition, direction)][:, 1]
        )
        for direction in nwb.DIRECTIONS
    ]
    null = numpy.mean(nulls, axis=0)
    return null
