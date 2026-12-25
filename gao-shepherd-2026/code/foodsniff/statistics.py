"""The descriptive statistics the paper reports, in one place so that every capsule computes them the same way."""

import numpy


def median_absolute_deviation(values: numpy.ndarray, /) -> float:
    """The median distance of the values from their median, without the normal-consistency scaling."""
    values = numpy.asarray(values, dtype=float)
    deviation = float(numpy.median(numpy.abs(values - numpy.median(values))))
    return deviation


def median_and_deviation(values: numpy.ndarray, /) -> tuple[float, float]:
    values = numpy.asarray(values, dtype=float)
    summary = (float(numpy.median(values)), median_absolute_deviation(values))
    return summary


def mean_and_deviation(values: numpy.ndarray, /) -> tuple[float, float]:
    """The mean and the sample standard deviation."""
    values = numpy.asarray(values, dtype=float)
    summary = (float(numpy.mean(values)), float(numpy.std(values, ddof=1)))
    return summary
