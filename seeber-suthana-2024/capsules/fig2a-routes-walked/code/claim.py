"""
Fig. 2a: the average walking routes of each participant against the instructed routes.

The paper: "All participants were able to successfully learn the navigational routes as instructed (Fig. 2a and
Extended Data Figs. 1b and 2)." It gives no number for the main experiment.
"""

import matplotlib.pyplot
import numpy

import navigation.nwb
import stamped.claims
import stamped.dandiset
import stamped.tables

CAPSULE = "fig2a-routes-walked"
LOCATION = 'Results, "Theta dynamics during real-world navigation"; Fig. 2a'
LIMIT_M = 0.5


def distance_to_route(points: numpy.ndarray, route: numpy.ndarray, /) -> numpy.ndarray:
    """The distance of each point to the nearest point of the route's line segments."""
    nearest = numpy.full(len(points), numpy.inf)
    for start, end in zip(route[:-1], route[1:]):
        along = end - start
        fraction = numpy.clip(((points - start) @ along) / (along @ along), 0, 1)
        distance = numpy.linalg.norm(points - (start + fraction[:, None] * along), axis=1)
        nearest = numpy.minimum(nearest, distance)
    return nearest


def main() -> None:
    arguments = stamped.tables.arguments()
    figures = navigation.nwb.load(arguments.manifest)

    rows = []
    figure, axis = matplotlib.pyplot.subplots(figsize=(5, 4.5))
    colors = {"left": "tab:cyan", "right": "tab:blue"}
    for (subject, direction), walk in sorted(figures.average_walks.items()):
        route = figures.instructed_routes[direction]
        distance = distance_to_route(walk, route)
        rows.append(
            {
                "subject": subject,
                "direction": direction,
                "rms_distance_m": float(numpy.sqrt(numpy.mean(distance**2))),
                "max_distance_m": float(distance.max()),
            }
        )
        axis.plot(walk[:, 0], walk[:, 1], color=colors[direction], linewidth=1)
    for direction, route in figures.instructed_routes.items():
        axis.plot(route[:, 0], route[:, 1], color="black", linewidth=1, linestyle=":")
    axis.set(xlabel="space [m]", ylabel="space [m]", xlim=(-8, 8), ylim=(-7.5, 7.5), aspect="equal")
    figure.savefig(arguments.out / "average_walks.png", dpi=100, bbox_inches="tight")
    stamped.tables.write_table(rows, path=arguments.out / "route_distance.tsv")

    worst = max(rows, key=lambda row: row["rms_distance_m"])
    supported = worst["rms_distance_m"] <= LIMIT_M
    claims = {
        "routes-walked": stamped.claims.test_claim(
            statement="All participants were able to successfully learn the navigational routes as instructed.",
            location=LOCATION,
            text=f"largest RMS distance {worst['rms_distance_m']:.2f} m ({worst['subject']}, {worst['direction']} route)",
            test={
                "name": "root-mean-square distance between a participant's average walk and the instructed route",
                "limit_m": LIMIT_M,
                "largest_rms_distance_m": round(worst["rms_distance_m"], 3),
                "walks": len(rows),
            },
            supported=supported,
            reported={"text": "all participants learned the routes"},
            criterion=(
                f"The paper gives no number. Qualitatively reproduced if the average walk of every participant on "
                f"both routes stays within {LIMIT_M} m, root mean square, of the instructed route, in a room of "
                "14.6 by 13.5 m. Not reproduced otherwise."
            ),
            outcome=stamped.claims.grade(reproduced=False, qualitatively=supported),
            evidence=(
                "The file holds one average walk per participant and route, 10 in all, and the corner points of "
                "both instructed routes. It holds no single walk, so the spread between trials is not tested."
            ),
        )
    }
    stamped.claims.write_claims(
        out=arguments.out, capsule=CAPSULE, claims=claims, assets=stamped.dandiset.read_manifest(arguments.manifest)
    )


if __name__ == "__main__":
    main()
