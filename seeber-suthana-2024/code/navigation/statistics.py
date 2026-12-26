"""The statistics of the paper, in one place so that every capsule computes them the same way.

The paper's Methods name each test without giving its code, and the authors' deposit holds only plotting scripts.
Each function says which sentence of the Methods it follows and what it had to assume.
"""

import numpy
import scipy.optimize
import scipy.signal
import scipy.stats

SEED = 20250310
PERMUTATIONS = 10_000
BOOTSTRAPS = 2_000


def generator(offset: int = 0, /) -> numpy.random.Generator:
    """A random generator that gives every capsule the same draws on every run."""
    random = numpy.random.default_rng(SEED + offset)
    return random


def cohens_d(first: numpy.ndarray, second: numpy.ndarray, /) -> float:
    """The difference of two means over the pooled sample standard deviation."""
    pooled = numpy.sqrt((numpy.var(first, ddof=1) + numpy.var(second, ddof=1)) / 2)
    effect = float((numpy.mean(first) - numpy.mean(second)) / pooled)
    return effect


def split_half_consistency(trials: numpy.ndarray, /, *, splits: int = 1000, random: numpy.random.Generator) -> float:
    """Temporal consistency: the mean correlation between the means of two random halves of the trials.

    "Trial numbers within each condition were randomly grouped into two data sets. We computed the average signals
    for each dataset and then calculated their linearly correlation using the Pearson correlation coefficient. This
    procedure was repeated 1,000 times." ``trials`` is time by trials.
    """
    count = trials.shape[1]
    correlations = numpy.empty(splits)
    for index in range(splits):
        order = random.permutation(count)
        first = trials[:, order[: count // 2]].mean(axis=1)
        second = trials[:, order[count // 2 :]].mean(axis=1)
        correlations[index] = numpy.corrcoef(first, second)[0, 1]
    consistency = float(correlations.mean())
    return consistency


def block_permutation(
    first: numpy.ndarray,
    second: numpy.ndarray,
    /,
    *,
    blocks: numpy.ndarray,
    random: numpy.random.Generator,
    permutations: int = PERMUTATIONS,
) -> float:
    """One-sided P that the mean of ``first`` exceeds that of ``second``, permuting within blocks.

    "The experimental conditions were compared using multilevel block permutation tests while restricting
    exchangeability blocks to each participant." Each channel has a value in both conditions. Here the condition
    labels of a channel are exchanged at random, channel by channel, which keeps every value within its participant
    and its channel. With five participants, exchanging whole participants instead allows only 32 permutations and
    cannot give the P < 0.001 the paper reports.
    """
    del blocks  # Exchanges within a channel are within its block by construction.
    difference = first - second
    observed = difference.mean()
    signs = random.choice([-1.0, 1.0], size=(permutations, len(difference)))
    null = (signs * difference).mean(axis=1)
    probability = float((1 + numpy.sum(null >= observed)) / (1 + permutations))
    return probability


def sign_flip(values: numpy.ndarray, /, *, random: numpy.random.Generator, permutations: int = PERMUTATIONS) -> float:
    """One-sided P that the mean of the values exceeds zero, flipping the sign of each value at random."""
    observed = values.mean()
    signs = random.choice([-1.0, 1.0], size=(permutations, len(values)))
    null = (signs * values).mean(axis=1)
    probability = float((1 + numpy.sum(null >= observed)) / (1 + permutations))
    return probability


def cluster_bootstrap(
    values: numpy.ndarray,
    /,
    *,
    blocks: numpy.ndarray,
    random: numpy.random.Generator,
    bootstraps: int = BOOTSTRAPS,
) -> tuple[float, float]:
    """The 95% interval of the mean, resampling participants and then the channels of each drawn participant.

    "We used cluster bootstrap to provide CIs for these non-parametric comparisons."
    """
    names = numpy.unique(blocks)
    members = {name: values[blocks == name] for name in names}
    means = numpy.empty(bootstraps)
    for index in range(bootstraps):
        drawn = random.choice(names, size=len(names))
        sample = numpy.concatenate([random.choice(members[name], size=len(members[name])) for name in drawn])
        means[index] = sample.mean()
    interval = (float(numpy.percentile(means, 2.5)), float(numpy.percentile(means, 97.5)))
    return interval


def mixed_model(response: numpy.ndarray, predictor: numpy.ndarray, /, *, groups: numpy.ndarray) -> dict:
    """A linear mixed-effects model of ``response`` on ``predictor`` with a random intercept for each participant.

    "The statistical significance of this correlation was evaluated using linear mixed-effect models using the
    participant numbers as a grouping variable." Fitted by maximum likelihood, the default of MATLAB's ``fitlme``,
    by profiling the likelihood over the ratio of the between-participant variance to the residual variance. The
    interval and P use a t distribution with n - 2 degrees of freedom, the residual method of ``fitlme``.
    """
    count = len(response)
    design = numpy.column_stack([numpy.ones(count), predictor])
    membership = (groups[:, None] == numpy.unique(groups)[None, :]).astype(float)

    def fit(ratio: float) -> tuple[float, numpy.ndarray, float, numpy.ndarray]:
        covariance = numpy.eye(count) + ratio * membership @ membership.T
        inverse = numpy.linalg.inv(covariance)
        information = design.T @ inverse @ design
        coefficients = numpy.linalg.solve(information, design.T @ inverse @ response)
        residual = response - design @ coefficients
        scale = float(residual @ inverse @ residual / count)
        deviance = count * numpy.log(scale) + numpy.linalg.slogdet(covariance)[1]
        return deviance, coefficients, scale, numpy.linalg.inv(information)

    best = scipy.optimize.minimize_scalar(lambda ratio: fit(ratio)[0], bounds=(0.0, 1e3), method="bounded")
    ratio = float(best.x) if fit(float(best.x))[0] < fit(0.0)[0] else 0.0
    _, coefficients, scale, inverse_information = fit(ratio)
    slope = float(coefficients[1])
    error = float(numpy.sqrt(scale * inverse_information[1, 1]))
    freedom = count - 2
    half = float(scipy.stats.t.ppf(0.975, freedom) * error)
    result = {
        "beta": slope,
        "standard_error": error,
        "df": freedom,
        "ci_low": slope - half,
        "ci_high": slope + half,
        "p": float(2 * scipy.stats.t.sf(abs(slope / error), freedom)),
        "participant_variance": ratio * scale,
        "residual_variance": scale,
    }
    return result


def correlation(first: numpy.ndarray, second: numpy.ndarray, /) -> float:
    coefficient = float(numpy.corrcoef(numpy.ravel(first), numpy.ravel(second))[0, 1])
    return coefficient


def shift_null(first: numpy.ndarray, second: numpy.ndarray, /) -> numpy.ndarray:
    """The correlation of two series at every circular shift of one against the other, shift 0 first.

    "This correlation was compared with values computed from randomly shifting the real-world and imagined
    navigation data 10,000 times to disrupt their temporal relationship." The series have a few thousand samples,
    so every shift is computed here, and a P value from them is exact where 10,000 random shifts sample it.
    Arrays of time by columns are shifted along time, all columns together.
    """
    first = numpy.atleast_2d(first.T).T - numpy.mean(first)
    second = numpy.atleast_2d(second.T).T - numpy.mean(second)
    spectrum = numpy.conj(numpy.fft.rfft(first, axis=0)) * numpy.fft.rfft(second, axis=0)
    products = numpy.fft.irfft(spectrum, n=len(first), axis=0).sum(axis=1)
    null = products / numpy.sqrt(numpy.sum(first**2) * numpy.sum(second**2))
    return null


def shift_probability(null: numpy.ndarray, /) -> float:
    """One-sided P of the unshifted correlation among the correlations at every shift."""
    probability = float(numpy.mean(null >= null[0] - 1e-12))
    return probability


def bootstrap_interval(
    statistic, *samples: numpy.ndarray, random: numpy.random.Generator, bootstraps: int = BOOTSTRAPS
) -> tuple[float, float]:
    """The 95% percentile interval of a statistic, resampling samples (rows) with replacement.

    The paper gives intervals for the reconstruction statistics without naming the method. Resampling single
    samples treats neighbouring time points as independent, which they are not, and gives the narrow intervals the
    paper prints.
    """
    values = numpy.empty(bootstraps)
    for index in range(bootstraps):
        drawn = [sample[random.integers(0, len(sample), size=len(sample))] for sample in samples]
        values[index] = statistic(*drawn)
    interval = (float(numpy.percentile(values, 2.5)), float(numpy.percentile(values, 97.5)))
    return interval


def paired_bootstrap_interval(
    statistic,
    first: numpy.ndarray,
    second: numpy.ndarray,
    /,
    *,
    random: numpy.random.Generator,
    bootstraps: int = BOOTSTRAPS,
) -> tuple[float, float]:
    """As ``bootstrap_interval``, drawing the same rows from both arrays."""
    values = numpy.empty(bootstraps)
    for index in range(bootstraps):
        rows = random.integers(0, len(first), size=len(first))
        values[index] = statistic(first[rows], second[rows])
    interval = (float(numpy.percentile(values, 2.5)), float(numpy.percentile(values, 97.5)))
    return interval


def median_absolute_error(errors: numpy.ndarray, /) -> float:
    """The paper's delta: the median size of the angle between actual and estimated position, in radians."""
    delta = float(numpy.median(numpy.abs(errors)))
    return delta


def label_permutation(
    first: numpy.ndarray,
    second: numpy.ndarray,
    /,
    *,
    random: numpy.random.Generator,
    permutations: int = PERMUTATIONS,
) -> float:
    """One-sided P that the median absolute error of ``first`` is smaller than that of ``second``.

    "We randomly reassigned the labels of reconstruction errors for the real-world and control conditions and
    averaged them 10,000 times, resulting in a permutation distribution."
    """
    pooled = numpy.abs(numpy.concatenate([first, second]))
    observed = numpy.median(pooled[: len(first)]) - numpy.median(pooled[len(first) :])
    count = 0
    for _ in range(permutations):
        order = random.permutation(len(pooled))
        difference = numpy.median(pooled[order[: len(first)]]) - numpy.median(pooled[order[len(first) :]])
        count += difference <= observed
    probability = float((1 + count) / (1 + permutations))
    return probability


def cross_correlogram(first: numpy.ndarray, second: numpy.ndarray, /) -> tuple[numpy.ndarray, numpy.ndarray]:
    """MATLAB's ``xcorr(first, second, 'coeff')``: lags in samples, and the correlation normalised to 1 at a match."""
    products = scipy.signal.correlate(first, second, mode="full")
    lags = scipy.signal.correlation_lags(len(first), len(second), mode="full")
    coefficients = products / numpy.sqrt(numpy.sum(first**2) * numpy.sum(second**2))
    return lags, coefficients


def circular_mean(angles: numpy.ndarray, /) -> tuple[float, float]:
    """The mean direction in radians and the mean resultant length."""
    vector = numpy.exp(1j * numpy.asarray(angles)).mean()
    summary = (float(numpy.angle(vector)), float(numpy.abs(vector)))
    return summary
