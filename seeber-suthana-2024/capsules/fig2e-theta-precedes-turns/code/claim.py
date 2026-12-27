"""
Fig. 2e: mean theta activity with the speed and angular velocity of the hips, aligned to turns.

The paper: "theta activity reached its peak significantly before the actual physical turns occurred
(dt = -0.94 s, 95% CI -1.05 to -0.80, P < 0.001, d = -1.09; Extended Data Fig. 6a-c), as captured by hip rotation
(Fig. 2e). As participants approached a turn, they naturally reduced their walking speed (Fig. 2e). Concurrently,
there was a significant increase in power at theta frequencies preceding this deceleration."
"""

import matplotlib.pyplot
import numpy

import navigation.nwb
import stamped.claims
import stamped.dandiset
import stamped.tables

CAPSULE = "fig2e-theta-precedes-turns"
LOCATION = 'Results, "Theta dynamics during real-world navigation"; Fig. 2e and Extended Data Fig. 6c'
REPORTED_INTERVAL = (-1.05, -0.80)


def main() -> None:
    arguments = stamped.tables.arguments()
    figures = navigation.nwb.load(arguments.manifest)
    turns = figures.turns

    theta_peak = float(turns.time[numpy.argmax(turns.theta)])
    rotation_peak = float(turns.time[numpy.argmax(turns.angular_velocity)])
    slowest = float(turns.time[numpy.argmin(turns.speed)])
    lead = theta_peak - rotation_peak
    stamped.tables.write_table(
        [
            {
                "time_s": float(time),
                "theta_z": float(theta),
                "theta_sem_z": float(error),
                "hip_speed_m_per_s": float(speed),
                "hip_angular_velocity": float(rotation),
            }
            for time, theta, error, speed, rotation in zip(
                turns.time, turns.theta, turns.theta_sem, turns.speed, turns.angular_velocity
            )
        ],
        path=arguments.out / "turn_aligned.tsv",
    )
    figure, axis = matplotlib.pyplot.subplots(figsize=(5, 4))
    axis.fill_between(turns.time, turns.theta - turns.theta_sem, turns.theta + turns.theta_sem, alpha=0.3)
    axis.plot(turns.time, turns.theta, label="theta [z]")
    axis.plot(turns.time, turns.speed, label="v [m/s]")
    axis.plot(turns.time, turns.angular_velocity, label="hip rotation")
    axis.axvline(0, color="black", linewidth=0.8)
    axis.set(xlabel="time from turn [s]", xlim=(-3, 1))
    axis.legend()
    figure.savefig(arguments.out / "turn_aligned.png", dpi=100, bbox_inches="tight")

    within = REPORTED_INTERVAL[0] <= lead <= REPORTED_INTERVAL[1]
    evidence = (
        "The file holds the group means of theta, hip speed and hip angular velocity from 3 s before to 1 s after "
        "a turn, not the series of each channel. The paper's -0.94 s is the mean over 18 channels of each channel's "
        "peak time, which the peak of the group mean need not equal. The file gives both behavioural series a "
        "starting time of 0 s; they are read here on the window of the theta series, as the authors plot them."
    )
    claims = {
        "theta-peak-lead": stamped.claims.number_claim(
            statement="Theta activity reached its peak significantly before the actual physical turns occurred, as captured by hip rotation.",
            location=LOCATION,
            value=round(lead, 3),
            text=f"{lead:.2f} s",
            unit="s",
            reported={"value": -0.94, "unit": "s", "ci": list(REPORTED_INTERVAL), "p": "< 0.001", "d": -1.09},
            criterion=(
                "Reproduced if the peak of the group mean theta leads the peak of hip rotation by a time within "
                "the paper's 95% interval, -1.05 to -0.80 s. Qualitatively reproduced if it leads it at all."
            ),
            outcome=stamped.claims.grade(reproduced=within, qualitatively=lead < 0),
            evidence=evidence,
            detail={"theta_peak_s": theta_peak, "hip_rotation_peak_s": rotation_peak},
        ),
        "slowing-at-turns": stamped.claims.test_claim(
            statement="As participants approached a turn, they naturally reduced their walking speed.",
            location=LOCATION,
            text=f"slowest {-slowest:.2f} s before the turn, at {turns.speed.min():.2f} m/s against {turns.speed.max():.2f} m/s",
            test={
                "name": "time of the lowest group mean hip speed in the window around a turn",
                "slowest_time_s": round(slowest, 3),
                "lowest_speed_m_per_s": round(float(turns.speed.min()), 3),
                "highest_speed_m_per_s": round(float(turns.speed.max()), 3),
            },
            supported=abs(slowest) <= 0.5,
            reported={"text": "walking speed falls towards a turn"},
            criterion="Qualitatively reproduced if the group mean speed is lowest within 0.5 s of the turn. The paper gives no number.",
            outcome=stamped.claims.grade(reproduced=False, qualitatively=abs(slowest) <= 0.5),
            evidence=evidence,
        ),
        "theta-before-slowing": stamped.claims.test_claim(
            statement="There was a significant increase in power at theta frequencies preceding this deceleration.",
            location=LOCATION,
            text=f"theta peaks {slowest - theta_peak:.2f} s before the speed is lowest",
            test={
                "name": "time of the peak of group mean theta against the time of the lowest group mean hip speed",
                "theta_peak_s": round(theta_peak, 3),
                "slowest_time_s": round(slowest, 3),
            },
            supported=theta_peak < slowest,
            reported={"text": "theta increases before the deceleration, cluster-based permutation test P < 0.001"},
            criterion=(
                "Qualitatively reproduced if the group mean theta peaks before the group mean speed is lowest. The "
                "paper's test needs the activity of each channel, which the Dandiset does not hold."
            ),
            outcome=stamped.claims.grade(reproduced=False, qualitatively=theta_peak < slowest),
            evidence=evidence,
        ),
    }
    stamped.claims.write_claims(
        out=arguments.out, capsule=CAPSULE, claims=claims, assets=stamped.dandiset.read_manifest(arguments.manifest)
    )


if __name__ == "__main__":
    main()
