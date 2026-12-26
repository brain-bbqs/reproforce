"""Where each array of the authors' deposit lies in the NWB file, and how far the two copies differ.

``MAPPING`` names, for every variable of the deposit's four MAT files, the function that rebuilds it from the NWB
file as ``navigation.nwb.read`` returns it, or ``None`` where the file does not hold it. ``compare`` applies them.
"""

import numpy

from . import nwb

SUBJECTS = ("S1", "S2", "S3", "S4", "S5")


def walks(figures: nwb.Figures, /, *, direction: str) -> numpy.ndarray:
    """The deposit's time by (z, x) by participant array, from the file's (x, y) columns."""
    stacked = numpy.stack([figures.average_walks[(subject, direction)][:, ::-1] for subject in SUBJECTS], axis=2)
    return stacked


def track(figures: nwb.Figures, /, *, direction: str) -> numpy.ndarray:
    """The group mean walk rounded to centimetres, as the deposit's plot_Figure2.m derives it."""
    rounded = numpy.round(walks(figures, direction=direction).mean(axis=2) / 0.01) * 0.01
    return rounded


def errors(figures: nwb.Figures, /, *, condition: str) -> numpy.ndarray:
    return figures.error_vectors[condition][:, None]


MAPPING = {
    "data_1.mat": {
        "route_L": lambda f: f.instructed_routes["left"][:, ::-1],
        "route_R": lambda f: f.instructed_routes["right"][:, ::-1],
        "iEEG_expl": lambda f: f.example_ieeg,
        "Theta_expl": lambda f: f.example_theta,
    },
    "data_2.mat": {
        "walks_left": lambda f: walks(f, direction="left"),
        "walks_right": lambda f: walks(f, direction="right"),
        "Theta_HPC_L": lambda f: f.hippocampal_theta["left"][:, None],
        "Theta_HPC_R": lambda f: f.hippocampal_theta["right"][:, None],
        "TF_expl_L": lambda f: f.example_power["left"],
        "TF_expl_R": lambda f: f.example_power["right"],
        "TF_turn": lambda f: f.turns.time_frequency,
        "Theta_turn": lambda f: f.turns.theta[:, None],
        "Theta_turn_sem": lambda f: f.turns.theta_sem[:, None],
        "dPhi_turn": lambda f: f.turns.angular_velocity[:, None],
        "v_turn": lambda f: f.turns.speed[:, None],
        "P4_turn_left": None,
        "P4_turn_right": None,
    },
    "data_3.mat": {
        "HPC_L2D": lambda f: numpy.column_stack([f.walk_theta[("real", "left")], f.walk_theta[("imagined", "left")]]),
        "HPC_R2D": lambda f: numpy.column_stack([f.walk_theta[("real", "right")], f.walk_theta[("imagined", "right")]]),
        "Theta_trials": lambda f: f.example_trials,
        "cnsty_grp": lambda f: numpy.column_stack([f.consistency[c] for c in ("control", "imagined", "real")]),
        "left_track": lambda f: track(f, direction="left"),
        "right_track": lambda f: track(f, direction="right"),
    },
    "data_4.mat": {
        "route_mdl_L": lambda f: f.route_model["left"],
        "route_mdl_R": lambda f: f.route_model["right"],
        "Walk_recon_L": lambda f: f.reconstruction[("real", "left")],
        "Walk_recon_R": lambda f: f.reconstruction[("real", "right")],
        "Imag_recon_L": lambda f: f.reconstruction[("imagined", "left")],
        "Imag_recon_R": lambda f: f.reconstruction[("imagined", "right")],
        "Ctrl_recon_L": None,
        "Ctrl_recon_R": None,
        "route_mdl_Lw": lambda f: f.route_model_warped["left"],
        "route_mdl_Rw": lambda f: f.route_model_warped["right"],
        "Walk_pos_Lw": lambda f: f.reconstruction_warped[("real", "left")],
        "Walk_pos_Rw": lambda f: f.reconstruction_warped[("real", "right")],
        "Imag_pos_Lw": lambda f: f.reconstruction_warped[("imagined", "left")],
        "Imag_pos_Rw": lambda f: f.reconstruction_warped[("imagined", "right")],
        "Ctrl_pos_Lw": lambda f: f.reconstruction_warped[("control", "left")],
        "Ctrl_pos_Rw": lambda f: f.reconstruction_warped[("control", "right")],
        "err_walk": lambda f: errors(f, condition="real"),
        "err_imag": lambda f: errors(f, condition="imagined"),
        "err_ctrl": lambda f: errors(f, condition="control"),
        "H2D_walk": lambda f: f.histograms["real"],
        "H2D_imag": lambda f: f.histograms["imagined"],
        "H2D_ctrl": lambda f: f.histograms["control"],
        "lin_ax": lambda f: f.histogram_axis[None, :],
        "ph_ax": lambda f: f.error_bin_edges[None, :],
        "seg_ax": lambda f: f.segment_position[:, None],
        "Theta_seg": lambda f: f.segment_theta,
        "N_seg": lambda f: numpy.array([[f.segment_samples]]),
        "left_track": lambda f: track(f, direction="left"),
        "right_track": lambda f: track(f, direction="right"),
        "seg_left": None,
        "seg_right": None,
    },
}
DERIVED = ("left_track", "right_track")


def compare(figures: nwb.Figures, deposit: dict[str, dict[str, numpy.ndarray]], /) -> list[dict]:
    """One row per variable of the deposit: whether the file holds it, and the largest difference between the two."""
    rows = []
    for name, variables in deposit.items():
        for variable, original in sorted(variables.items()):
            rebuild = MAPPING[name].get(variable, None) if variable in MAPPING[name] else None
            row = {
                "file": name,
                "variable": variable,
                "shape": "x".join(str(size) for size in original.shape),
                "values": int(original.size),
                "in_nwb": "no" if rebuild is None else "derived" if variable in DERIVED else "yes",
                "same_shape": "n/a",
                "max_abs_difference": "n/a",
                "max_abs_value": float(numpy.max(numpy.abs(original))),
                "identical": "n/a",
            }
            if rebuild is not None:
                copy = numpy.asarray(rebuild(figures))
                row["same_shape"] = "yes" if copy.shape == original.shape else "no"
                if copy.shape == original.shape:
                    difference = float(numpy.max(numpy.abs(copy - original)))
                    row["max_abs_difference"] = difference
                    row["identical"] = "yes" if numpy.array_equal(copy, original) else "no"
            rows.append(row)
    return rows
