"""
Fig. 2B and 2C: when the breathing phase is locked to food sniffs.

The paper: "The PLV was significantly higher than the shuffled data starting at 26 +/- 7 ms before the event time and
lasting until 160 +/- 7 ms after."
"""

import numpy

import foodsniff.breathing
import foodsniff.capsule
import foodsniff.claims
import foodsniff.dandiset

CAPSULE = "fig2c-phase-locking-window"
LOCATION = 'Results, "The breathing rhythm adjusts abruptly around food sniffs"; Fig. 2B and 2C'
BINS = 150
SPAN_S = 1.0
REPEATS = 2000
SEED = 0
INTERVAL = 99.8
BIN_MS = 1000 * SPAN_S / BINS
OFFSETS = -SPAN_S / 2 + (numpy.arange(BINS) + 0.5) * SPAN_S / BINS


def resultant(phases: list[numpy.ndarray], /) -> numpy.ndarray:
    """The length, per time bin, of the mean over mice of each mouse's mean phase vector.

    This is the phase-locking value of the histogram that averages the mice's phase-time histograms.
    """
    vectors = [numpy.exp(1j * phase).mean(axis=0) for phase in phases]
    length = numpy.abs(numpy.mean(vectors, axis=0))
    return length


def unbiased(value: numpy.ndarray, /, *, count: int) -> numpy.ndarray:
    """The correction of the paper's Methods for the bias of the estimator with ``count`` samples."""
    bias = 0.5 * numpy.sqrt(numpy.pi / count)
    corrected = (value - bias) / (1 - bias)
    return corrected


def main() -> None:
    arguments = foodsniff.capsule.arguments()
    loaded = foodsniff.capsule.load(arguments.manifest)
    table = foodsniff.capsule.latency_table(loaded)
    times = {
        path: numpy.array([row["sniff_time_s"] for row in table if row["path"] == path])
        for path in sorted({row["path"] for row in table})
    }
    recordings = [recording for recording in loaded if recording.row["path"] in times]
    generator = numpy.random.default_rng(SEED)
    subjects = sorted({recording.subject for recording in recordings})
    observed: dict[str, list] = {subject: [] for subject in subjects}
    shuffled = [{subject: [] for subject in subjects} for _ in range(REPEATS)]
    for recording in recordings:
        session = recording.session
        phase = foodsniff.breathing.instantaneous_phase(session.thermistor, rate=session.analog_rate)
        duration = len(phase) / session.analog_rate

        def sample(times: numpy.ndarray, /) -> numpy.ndarray:
            moments = (times[:, None] + OFFSETS[None, :]) % duration
            sampled = phase[(moments * session.analog_rate).astype(int)]
            return sampled

        events = times[recording.row["path"]]
        observed[recording.subject].append(sample(events))
        for repeat in range(REPEATS):
            shift = generator.uniform(0, 1, len(events))
            shuffled[repeat][recording.subject].append(sample(events + shift))

    count = sum(len(events) for events in times.values())
    value = unbiased(resultant([numpy.concatenate(observed[subject]) for subject in subjects]), count=count)
    null = numpy.stack(
        [
            unbiased(resultant([numpy.concatenate(repeat[subject]) for subject in subjects]), count=count)
            for repeat in shuffled
        ]
    )
    upper = numpy.percentile(null, 100 - (100 - INTERVAL) / 2, axis=0)
    above = value > upper
    peak = int(numpy.argmax(value))
    first = last = peak
    while first > 0 and above[first - 1]:
        first -= 1
    while last < BINS - 1 and above[last + 1]:
        last += 1
    onset, offset = 1000 * OFFSETS[first], 1000 * OFFSETS[last]
    foodsniff.capsule.write_table(
        [
            {
                "time_ms": 1000 * OFFSETS[index],
                "plv": value[index],
                "shuffled_upper": upper[index],
                "above": bool(above[index]),
            }
            for index in range(BINS)
        ],
        path=arguments.out / "phase_locking.tsv",
    )

    evidence = (
        f"{count} food sniffs of {len(subjects)} mice with a pellet in hand. The phase is that of the 1 to 30 Hz band of the thermistor signal "
        f"(Hilbert transform), sampled in {BINS} bins of {BIN_MS:.1f} ms around each food sniff. The value is that of the "
        f"histogram averaging the mice, with the paper's bias correction, against {REPEATS} repeats of every sniff shifted "
        f"by 0 to 1 s (the paper used 10,000), whose {INTERVAL} % interval gives the upper bound. The window is the run of "
        "bins above that bound that holds the peak. phase_locking.tsv holds every bin."
    )
    criterion = (
        f"Reproduced if within two bins ({2 * BIN_MS:.0f} ms) of the reported time. Qualitatively reproduced if locking "
        "starts within 100 ms before the food sniff and ends 100 to 250 ms after it."
    )
    qualitative = bool(-100 <= onset < 0 and 100 <= offset <= 250 and above[peak])
    claims = {
        "locking-onset": foodsniff.claims.number_claim(
            statement="The phase-locking value is significantly higher than the shuffled data starting 26 +/- 7 ms before the event time.",
            location=LOCATION,
            value=round(float(onset), 1),
            text=f"{-onset:.0f} ms before" if onset < 0 else f"{onset:.0f} ms after",
            unit="ms",
            reported={"value": -26, "bin": 7, "unit": "ms"},
            criterion=criterion,
            outcome=foodsniff.claims.grade(
                reproduced=foodsniff.claims.within(value=float(onset), reported=-26, tolerance=2 * BIN_MS),
                qualitatively=qualitative,
            ),
            evidence=evidence,
            detail={"peak_value": round(float(value[peak]), 3), "peak_time_ms": round(float(1000 * OFFSETS[peak]), 1)},
        ),
        "locking-offset": foodsniff.claims.number_claim(
            statement="The phase-locking value stays significantly higher than the shuffled data until 160 +/- 7 ms after the event time.",
            location=LOCATION,
            value=round(float(offset), 1),
            text=f"{offset:.0f} ms after",
            unit="ms",
            reported={"value": 160, "bin": 7, "unit": "ms"},
            criterion=criterion,
            outcome=foodsniff.claims.grade(
                reproduced=foodsniff.claims.within(value=float(offset), reported=160, tolerance=2 * BIN_MS),
                qualitatively=qualitative,
            ),
            evidence=evidence,
        ),
    }
    foodsniff.claims.write_claims(
        out=arguments.out, capsule=CAPSULE, claims=claims, assets=foodsniff.dandiset.read_manifest(arguments.manifest)
    )


if __name__ == "__main__":
    main()
