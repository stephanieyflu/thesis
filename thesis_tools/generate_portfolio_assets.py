"""Build portfolio figures, GIFs, and trace data from the thesis outputs.

Reads the cached run-level files under ``results_final/`` (not committed; they
are large) and writes web assets under ``docs/assets/``. Incident animations
are new draws from ``run_single_event_trace`` using the thesis parameter
values. They illustrate one incident; they are not averages.

The experimental model is not modified. If the run-level files are missing,
figure generation stops with an error and the animation assets are not a
substitute for those results.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.lines import Line2D
from matplotlib.patches import Circle
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.cfr_sim.experiment_grid import (  # noqa: E402
    THESIS_ACCEPTANCE_SCENARIOS,
    THESIS_DENSITIES_BY_ENV,
    THESIS_EMS_PRESETS,
)
from src.cfr_sim.simulation import run_single_event_trace  # noqa: E402

ASSETS = ROOT / "docs" / "assets"
FIG = ASSETS / "figures"
GIF = ASSETS / "gifs"
DATA = ASSETS / "data"

MAIN_CSV = ROOT / "results_final" / "run_level_for_slides_main_thesis_archetype_grid_ems5_10.csv"
TRAVEL_CSV = ROOT / "results_final" / "run_level_for_slides_travel_thesis_archetype_grid_ems5_10.csv"
BASELINE_SUMMARY = (
    ROOT
    / "results_final"
    / "slides_figures_main_thesis_archetype_grid_ems5_10"
    / "baseline_policy_environment_summary_main.csv"
)

POLICY_ORDER = [
    "HeartRunner",
    "Mobile Lifesaver",
    "GoodSAM",
    "Hartslagnu",
    "Momentum",
    "PulsePoint_and_myResponder",
    "EMS only",
]
DISPLAY = {
    "HeartRunner": "Heartrunner",
    "Mobile Lifesaver": "Mobile Lifesaver",
    "GoodSAM": "GoodSAM",
    "Hartslagnu": "Hartslagnu",
    "Momentum": "Momentum",
    "PulsePoint_and_myResponder": "PulsePoint / myResponder",
    "EMS only": "EMS only",
}
COLORS = {
    "HeartRunner": "#1f3b5c",
    "Mobile Lifesaver": "#2f6f5e",
    "GoodSAM": "#3d6f8f",
    "Hartslagnu": "#6e5844",
    "Momentum": "#a56b2b",
    "PulsePoint_and_myResponder": "#8d4540",
    "EMS only": "#6d7580",
}
MARKERS = {
    "HeartRunner": "o",
    "Mobile Lifesaver": "s",
    "GoodSAM": "D",
    "Hartslagnu": "^",
    "Momentum": "v",
    "PulsePoint_and_myResponder": "P",
    "EMS only": "X",
}
DENSITY_ORDER = ["low", "mid_low", "medium", "mid_high", "high"]
DENSITY_LABELS = ["Low", "Mid-low", "Medium", "Mid-high", "High"]
ACCEPT_ORDER = [f"acc_v{i}" for i in range(1, 7)]
TRAVEL_FACTOR = {"trav_v1": 0.60, "trav_v2": 0.80, "trav_v3": 1.00, "trav_v4": 1.20, "trav_v5": 1.40}

# Thesis Table "Baseline simulation results", rounded to 3 decimals.
# Reference slice: low density, acceptance tier 3, baseline travel, EMS preset 5/10.
THESIS_TABLE = {
    ("urban", "Mobile Lifesaver"): (4.495, 0.838, 10.000, 0.250),
    ("urban", "PulsePoint_and_myResponder"): (4.640, 0.812, 1.599, 0.166),
    ("urban", "Hartslagnu"): (4.508, 0.838, 5.621, 0.241),
    ("urban", "Momentum"): (4.538, 0.836, 3.598, 0.224),
    ("urban", "GoodSAM"): (4.496, 0.838, 6.878, 0.248),
    ("urban", "HeartRunner"): (4.495, 0.838, 10.000, 0.250),
    ("urban", "EMS only"): (5.000, 0.748, 0.000, 0.000),
    ("rural", "Mobile Lifesaver"): (8.124, 0.239, 3.000, 0.427),
    ("rural", "PulsePoint_and_myResponder"): (9.395, 0.145, 0.479, 0.099),
    ("rural", "Hartslagnu"): (8.554, 0.236, 1.686, 0.295),
    ("rural", "Momentum"): (8.893, 0.216, 1.079, 0.206),
    ("rural", "GoodSAM"): (8.119, 0.240, 2.962, 0.427),
    ("rural", "HeartRunner"): (8.124, 0.239, 3.000, 0.427),
    ("rural", "EMS only"): (10.001, 0.056, 0.000, 0.000),
}

INK = "#1c3147"
MUTED = "#5c6570"
PAPER = "#f7f4ee"
GRID = "#e4dfd6"
HEAT = LinearSegmentedColormap.from_list(
    "paper_navy",
    ["#f4efe6", "#d7e2ea", "#7d9aaf", "#1f3b5c"],
)


def _style() -> None:
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 10,
            "axes.titlesize": 11.5,
            "axes.titleweight": "bold",
            "axes.titlelocation": "left",
            "axes.labelsize": 9.5,
            "xtick.labelsize": 9.5,
            "ytick.labelsize": 9.5,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.spines.left": False,
            "axes.spines.bottom": False,
            "axes.grid": False,
            "figure.facecolor": PAPER,
            "axes.facecolor": PAPER,
            "savefig.facecolor": PAPER,
            "axes.labelcolor": MUTED,
            "axes.titlecolor": INK,
            "xtick.color": MUTED,
            "ytick.color": MUTED,
            "text.color": INK,
            "xtick.major.size": 0,
            "ytick.major.size": 0,
            "legend.frameon": False,
            "legend.fontsize": 9,
            "legend.handlelength": 1.6,
            "legend.columnspacing": 1.4,
        }
    )


def _quiet(ax, horizontal: bool = True) -> None:
    if horizontal:
        ax.yaxis.grid(True, color=GRID, linewidth=0.8, zorder=0)
    else:
        ax.xaxis.grid(True, color=GRID, linewidth=0.8, zorder=0)
    ax.set_axisbelow(True)
    ax.tick_params(length=0, pad=4)
    for spine in ax.spines.values():
        spine.set_visible(False)


def _series(ax, x, y, policy: str) -> None:
    ax.plot(
        x,
        y,
        color=COLORS[policy],
        marker=MARKERS[policy],
        linestyle=(0, (2.4, 1.8)) if policy == "EMS only" else "solid",
        linewidth=1.4 if policy == "EMS only" else 1.9,
        markersize=5.5,
        markeredgecolor=PAPER,
        markeredgewidth=0.9,
        label=DISPLAY[policy],
        zorder=3,
    )


def _legend(fig, handles, labels, ncol: int) -> None:
    fig.legend(handles, labels, loc="outside lower center", ncol=ncol, frameon=False)


def _save(fig, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=200, bbox_inches="tight", pad_inches=0.12)
    plt.close(fig)
    print(f"  wrote {path.relative_to(ROOT)}")


def _require_results() -> None:
    missing = [path for path in (MAIN_CSV, TRAVEL_CSV) if not path.exists()]
    if missing:
        joined = "\n  ".join(str(path) for path in missing)
        raise SystemExit(
            "Cannot build result figures because the run-level thesis outputs are not present:\n"
            f"  {joined}\n"
            "These files are produced by the full experiment grid and are intentionally not in git. "
            "Run the thesis slices first, or keep the already generated files under results_final/."
        )


def _load() -> tuple[pd.DataFrame, pd.DataFrame]:
    main = pd.read_csv(MAIN_CSV)
    travel = pd.read_csv(TRAVEL_CSV)
    main = main[main["policy"].isin(POLICY_ORDER)].copy()
    travel = travel[travel["policy"].isin(POLICY_ORDER)].copy()
    return main, travel


def _flatten_means(df: pd.DataFrame) -> pd.DataFrame:
    """Mean, sample std, and replication count for each scenario cell and policy."""
    metrics = [
        "first_arrival_time",
        "num_redundant",
        "num_alerted",
        "num_accepted",
        "cfr_beats_ems",
        "coverage_5",
        "coverage_6",
        "coverage_7",
        "coverage_8",
        "coverage_9",
        "coverage_10",
    ]
    keys = ["policy", "environment", "acceptance_label", "density_label", "speed_label"]
    means = df.groupby(keys, as_index=False)[metrics].mean()
    stds = df.groupby(keys, as_index=False)[metrics].std()
    counts = df.groupby(keys, as_index=False)["run_id"].nunique().rename(columns={"run_id": "n_runs"})
    stds = stds.rename(columns={metric: f"{metric}_std" for metric in metrics})
    out = means.merge(stds, on=keys).merge(counts, on=keys)
    return out


def _reference(means: pd.DataFrame) -> pd.DataFrame:
    return means[
        (means["acceptance_label"] == "acc_v3")
        & (means["density_label"] == "low")
        & (means["speed_label"] == "baseline")
    ].copy()


def _verify(reference: pd.DataFrame) -> None:
    if not BASELINE_SUMMARY.exists():
        print("  skipped summary-file cross-check (baseline summary CSV not found)")
    else:
        published = pd.read_csv(BASELINE_SUMMARY)
        for _, row in published.iterrows():
            match = reference[
                (reference["environment"] == row["environment"]) & (reference["policy"] == row["policy"])
            ]
            if match.empty:
                raise SystemExit(f"Reference slice is missing {row['environment']} / {row['policy']}")
            got = float(match["first_arrival_time"].iloc[0])
            exp = float(row["mean_first_arrival_minutes"])
            if abs(got - exp) > 1e-6:
                raise SystemExit(
                    f"Reference mean mismatch for {row['environment']} {row['policy']}: {got} vs published {exp}"
                )
    for (env, policy), (t_first, p6, alerts, cfr) in THESIS_TABLE.items():
        match = reference[(reference["environment"] == env) & (reference["policy"] == policy)]
        if match.empty:
            raise SystemExit(f"Thesis table row missing from results: {env} {policy}")
        got = (
            round(float(match["first_arrival_time"].iloc[0]), 3),
            round(float(match["coverage_6"].iloc[0]), 3),
            round(float(match["num_alerted"].iloc[0]), 3),
            round(float(match["cfr_beats_ems"].iloc[0]), 3),
        )
        if got != (t_first, p6, alerts, cfr):
            raise SystemExit(f"Thesis table mismatch for {env} {policy}: computed {got}, table {(t_first, p6, alerts, cfr)}")
    print("  reference slice matches the thesis baseline table")


def _win_shares(means: pd.DataFrame, metric: str, higher_is_better: bool) -> dict:
    """Share of scenario cells in which each policy is best. Ties count for every tied policy."""
    cell = ["environment", "density_label", "acceptance_label", "speed_label"]
    shares = {policy: 0 for policy in POLICY_ORDER}
    n_cells = 0
    strict = {policy: 0 for policy in POLICY_ORDER}
    for _, group in means.groupby(cell):
        n_cells += 1
        values = group.set_index("policy")[metric]
        target = values.max() if higher_is_better else values.min()
        tied = [policy for policy, value in values.items() if abs(float(value) - float(target)) <= 1e-9]
        for policy in tied:
            shares[policy] += 1
        if len(tied) == 1:
            strict[tied[0]] += 1
    return {
        "n_cells": n_cells,
        "tied_for_best": {policy: shares[policy] for policy in POLICY_ORDER},
        "strict_best": {policy: strict[policy] for policy in POLICY_ORDER},
    }


def _ordered(df: pd.DataFrame) -> pd.DataFrame:
    present = [policy for policy in POLICY_ORDER if policy in set(df["policy"])]
    return df.set_index("policy").loc[present].reset_index()


def plot_baseline_arrival(reference: pd.DataFrame) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(7.6, 3.4), sharey=True, layout="constrained")
    for ax, env in zip(axes, ["urban", "rural"]):
        part = _ordered(reference[reference["environment"] == env])
        y = np.arange(len(part))
        ax.barh(
            y,
            part["first_arrival_time"],
            color=[COLORS[p] for p in part["policy"]],
            height=0.62,
            zorder=2,
        )
        _quiet(ax, horizontal=False)
        ax.set_yticks(y)
        ax.set_yticklabels([DISPLAY[p] for p in part["policy"]], color=INK)
        ax.set_xlabel("Minutes")
        ax.set_title(env.capitalize(), pad=8)
        ceiling = float(part["first_arrival_time"].max())
        for yi, value in zip(y, part["first_arrival_time"]):
            ax.text(value + ceiling * 0.02, yi, f"{value:.2f}", va="center", fontsize=8.5, color=MUTED)
        ax.set_xlim(0, ceiling * 1.16)
        ax.set_xticks(range(0, int(round(ceiling)) + 1, 1 if ceiling <= 6 else 2))
    axes[0].invert_yaxis()
    _save(fig, FIG / "baseline_first_arrival.png")


def plot_baseline_volunteer(reference: pd.DataFrame) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(7.6, 3.1), sharey=True, layout="constrained")
    for ax, env in zip(axes, ["urban", "rural"]):
        part = _ordered(reference[reference["environment"] == env])
        part = part[part["policy"] != "EMS only"]
        y = np.arange(len(part))
        values = part["cfr_beats_ems"].to_numpy(dtype=float) * 100
        ax.barh(y, values, color=[COLORS[p] for p in part["policy"]], height=0.62, zorder=2)
        _quiet(ax, horizontal=False)
        ax.set_yticks(y)
        ax.set_yticklabels([DISPLAY[p] for p in part["policy"]], color=INK)
        ax.set_xlabel("% of incidents")
        ax.set_title(env.capitalize(), pad=8)
        ax.set_xlim(0, 54)
        ax.set_xticks([0, 10, 20, 30, 40, 50])
        for yi, value in zip(y, values):
            ax.text(value + 1.0, yi, f"{value:.0f}%", va="center", fontsize=8.5, color=MUTED)
    axes[0].invert_yaxis()
    _save(fig, FIG / "baseline_volunteer_before_ems.png")


def plot_tradeoff(reference: pd.DataFrame) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(7.6, 3.5), sharey=False, layout="constrained")
    for ax, env in zip(axes, ["urban", "rural"]):
        part = reference[(reference["environment"] == env) & (reference["policy"] != "EMS only")]
        _quiet(ax)
        for _, row in part.iterrows():
            ax.scatter(
                row["num_alerted"],
                row["first_arrival_time"],
                s=90,
                color=COLORS[row["policy"]],
                marker=MARKERS[row["policy"]],
                edgecolor=PAPER,
                linewidth=0.8,
                zorder=3,
            )
        ax.set_title(env.capitalize(), pad=8)
        ax.set_xlabel("Alerts per incident")
        ax.set_ylabel("First arrival (min)" if env == "urban" else "")
    handles = [
        Line2D(
            [0],
            [0],
            marker=MARKERS[p],
            color="none",
            markerfacecolor=COLORS[p],
            markeredgecolor=PAPER,
            markersize=7,
            label=DISPLAY[p],
        )
        for p in POLICY_ORDER
        if p != "EMS only"
    ]
    _legend(fig, handles, [handle.get_label() for handle in handles], ncol=3)
    _save(fig, FIG / "baseline_tradeoff.png")


def plot_density(means: pd.DataFrame) -> None:
    part = means[(means["acceptance_label"] == "acc_v3") & (means["speed_label"] == "baseline")]
    fig, axes = plt.subplots(2, 2, figsize=(7.6, 5.6), sharex=True, layout="constrained")
    specs = [
        ("first_arrival_time", "First arrival (min)"),
        ("cfr_beats_ems", "Volunteer first"),
    ]
    for col, env in enumerate(["urban", "rural"]):
        for row, (metric, ylabel) in enumerate(specs):
            ax = axes[row, col]
            _quiet(ax)
            env_df = part[part["environment"] == env]
            for policy in POLICY_ORDER:
                series = env_df[env_df["policy"] == policy].set_index("density_label").reindex(DENSITY_ORDER)
                _series(ax, np.arange(len(DENSITY_ORDER)), series[metric], policy)
            ax.set_xticks(np.arange(len(DENSITY_ORDER)))
            ax.set_xticklabels(DENSITY_LABELS)
            if row == 0:
                ax.set_title(env.capitalize(), pad=8)
            if col == 0:
                ax.set_ylabel(ylabel)
            if metric == "cfr_beats_ems":
                ax.set_ylim(-0.04, 1.06)
                ax.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
                ax.set_yticklabels(["0%", "25%", "50%", "75%", "100%"])
    handles, labels = axes[0, 0].get_legend_handles_labels()
    _legend(fig, handles, labels, ncol=4)
    _save(fig, FIG / "density_sensitivity.png")


def plot_travel(travel_means: pd.DataFrame) -> None:
    part = travel_means[(travel_means["acceptance_label"] == "acc_v3") & (travel_means["density_label"] == "medium")]
    fig, axes = plt.subplots(1, 2, figsize=(7.6, 3.6), sharey=False, layout="constrained")
    factors = [TRAVEL_FACTOR[key] for key in TRAVEL_FACTOR]
    for ax, env in zip(axes, ["urban", "rural"]):
        _quiet(ax)
        env_df = part[part["environment"] == env]
        for policy in POLICY_ORDER:
            series = env_df[env_df["policy"] == policy].set_index("speed_label").reindex(list(TRAVEL_FACTOR))
            _series(ax, factors, series["first_arrival_time"], policy)
        ax.set_title(env.capitalize(), pad=8)
        ax.set_xlabel("Volunteer speed (x baseline)")
        ax.set_ylabel("First arrival (min)" if env == "urban" else "")
        ax.set_xticks(factors)
        ax.set_xticklabels([f"{factor:.1f}x" for factor in factors])
    handles, labels = axes[0].get_legend_handles_labels()
    _legend(fig, handles, labels, ncol=4)
    _save(fig, FIG / "travel_friction.png")


def plot_coverage(reference: pd.DataFrame) -> None:
    thresholds = list(range(5, 11))
    fig, axes = plt.subplots(1, 2, figsize=(7.6, 3.6), sharey=True, layout="constrained")
    for ax, env in zip(axes, ["urban", "rural"]):
        _quiet(ax)
        part = reference[reference["environment"] == env]
        ax.axvline(6, color="#cfc8bb", linewidth=1, linestyle=(0, (3, 3)), zorder=1)
        ax.text(6.1, 1.02, "6 min", ha="left", va="top", fontsize=8.5, color="#8d877c")
        for policy in POLICY_ORDER:
            row = part[part["policy"] == policy].iloc[0]
            ys = [row[f"coverage_{t}"] for t in thresholds]
            _series(ax, thresholds, ys, policy)
        ax.set_title(env.capitalize(), pad=8)
        ax.set_xlabel("Minutes after the call")
        ax.set_ylabel("Someone has arrived" if env == "urban" else "")
        ax.set_xticks(thresholds)
        ax.set_ylim(-0.04, 1.06)
        ax.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
        ax.set_yticklabels(["0%", "25%", "50%", "75%", "100%"])
    handles, labels = axes[0].get_legend_handles_labels()
    _legend(fig, handles, labels, ncol=4)
    _save(fig, FIG / "coverage_curves.png")


def plot_acceptance_heatmap(means: pd.DataFrame) -> None:
    part = means[(means["policy"] == "HeartRunner") & (means["speed_label"] == "baseline")]
    fig, axes = plt.subplots(1, 2, figsize=(7.6, 3.3), sharey=True, layout="constrained")
    for ax, env in zip(axes, ["urban", "rural"]):
        grid = (
            part[part["environment"] == env]
            .pivot(index="density_label", columns="acceptance_label", values="cfr_beats_ems")
            .reindex(index=DENSITY_ORDER, columns=ACCEPT_ORDER)
        )
        values = grid.to_numpy(dtype=float)
        ax.pcolormesh(
            np.arange(-0.5, 6.5),
            np.arange(-0.5, 5.5),
            values,
            cmap=HEAT,
            vmin=0,
            vmax=1,
            edgecolors=PAPER,
            linewidth=2.5,
        )
        ax.set_xlim(-0.5, 5.5)
        ax.set_ylim(4.5, -0.5)
        ax.set_xticks(range(6))
        ax.set_xticklabels([f"T{i}" for i in range(1, 7)])
        ax.set_yticks(range(5))
        ax.set_yticklabels(DENSITY_LABELS, color=INK)
        ax.set_xlabel("Acceptance tier")
        ax.set_title(env.capitalize(), pad=8)
        ax.tick_params(length=0)
        for spine in ax.spines.values():
            spine.set_visible(False)
        for i in range(values.shape[0]):
            for j in range(values.shape[1]):
                value = values[i, j]
                color = PAPER if value >= 0.62 else INK
                ax.text(j, i, f"{value:.0%}", ha="center", va="center", fontsize=8, color=color)
    _save(fig, FIG / "acceptance_density_heartrunner.png")


def _trace_payload(trace: dict) -> dict:
    responders = []
    for person in trace["responders"]:
        distance = float(person["distance"])
        angle = float(person["angle"])
        responders.append(
            {
                "x": round(distance * float(np.cos(angle)), 4),
                "y": round(distance * float(np.sin(angle)), 4),
                "alerted": bool(person["alerted"]),
                "accepted": bool(person["accepted"]),
                "alert": None if person.get("alert_time_min") is None else round(float(person["alert_time_min"]), 3),
                "move": None if person["start_move_time"] is None else round(float(person["start_move_time"]), 3),
                "arrive": None if person["arrival_time"] is None else round(float(person["arrival_time"]), 3),
            }
        )
    return {
        "policy": trace["policy"],
        "display": DISPLAY.get(trace["policy"], trace["policy"]),
        "tFirst": round(float(trace["t_first"]), 3),
        "tAmbulance": round(float(trace["t_ambulance"]), 3),
        "firstSource": trace["first_source"],
        "success": bool(trace["success"]),
        "alerted": int(sum(1 for person in responders if person["alerted"])),
        "accepted": int(sum(1 for person in responders if person["accepted"])),
        "ambulance": {
            "x": round(float(trace["ambulance_start_x"]), 4),
            "y": round(float(trace["ambulance_start_y"]), 4),
        },
        "responders": responders,
    }


def _score_traces(traces: list[dict]) -> float:
    by_name = {trace["policy"]: trace for trace in traces}
    heart = by_name["HeartRunner"]
    good = by_name["GoodSAM"]
    pulse = by_name["PulsePoint_and_myResponder"]
    score = 0.0
    counts = [heart["alerted"], good["alerted"], pulse["alerted"]]
    score += 3.0 * len(set(counts))
    if heart["alerted"] > pulse["alerted"]:
        score += 4
    if good["alerted"] not in {heart["alerted"], pulse["alerted"]}:
        score += 2
    good_times = [person["alert"] or 0 for person in good["responders"] if person["alerted"]]
    if good_times and max(good_times) > 0:
        score += 6  # phased expansion is visible
    if heart["accepted"] >= 1 and pulse["alerted"] >= 1:
        score += 2
    if any(person["accepted"] and not person["alerted"] for person in heart["responders"]):
        score -= 5
    return score


def _run_visual_scenario(env: str, density: str, seed: int) -> list[dict]:
    n_resp = int(THESIS_DENSITIES_BY_ENV[env][density])
    acceptance = THESIS_ACCEPTANCE_SCENARIOS["acc_v3"]
    ems = THESIS_EMS_PRESETS["5_10"][env]
    policies = ["HeartRunner", "GoodSAM", "PulsePoint_and_myResponder"]
    traces = []
    for policy in policies:
        trace = run_single_event_trace(
            policy_name=policy,
            env_name=env,
            num_responders=n_resp,
            ambulance_mean=float(ems["mean"]),
            ambulance_std=float(ems["std"]),
            acceptance_cfg=acceptance,
            seed=seed,
            distance_mode="uniform_1km",
            max_distance_km=1.0,
        )
        traces.append(_trace_payload(trace))
    return traces


def choose_traces() -> dict:
    """Pick a deterministic seed whose one incident shows the rules apart."""
    scenarios = {}
    for env, density in (("urban", "mid_low"), ("rural", "medium")):
        best_seed = None
        best_score = -1.0
        best_traces = None
        for seed in range(1, 41):
            traces = _run_visual_scenario(env, density, seed)
            score = _score_traces(traces)
            if score > best_score:
                best_score = score
                best_seed = seed
                best_traces = traces
        scenarios[env] = {
            "environment": env,
            "density": density,
            "responders": int(THESIS_DENSITIES_BY_ENV[env][density]),
            "acceptance": "acc_v3",
            "emsPreset": "5_10",
            "seed": int(best_seed),
            "score": best_score,
            "policies": best_traces,
        }
        print(f"  trace {env} {density} seed {best_seed} score {best_score}")
    return scenarios


def _fig_image(fig, dpi: int) -> Image.Image:
    from io import BytesIO

    buffer = BytesIO()
    fig.savefig(buffer, format="png", dpi=dpi)
    buffer.seek(0)
    image = Image.open(buffer).convert("RGB")
    image.load()
    plt.close(fig)
    return image


def _save_gif(frames: list[Image.Image], path: Path, duration_ms: int) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    frames[0].save(
        path,
        save_all=True,
        append_images=frames[1:],
        duration=duration_ms,
        loop=0,
        optimize=False,
        disposal=2,
    )
    print(f"  wrote {path.relative_to(ROOT)} ({path.stat().st_size / 1e6:.2f} MB, {len(frames)} frames)")


def _draw_incident(ax, payload: dict, t: float, title: str) -> None:
    ax.set_aspect("equal")
    ax.set_xlim(-1.15, 1.15)
    ax.set_ylim(-1.22, 1.22)
    ax.set_facecolor(PAPER)
    ax.grid(False)
    ax.set_xticks([])
    ax.set_yticks([])
    for spine in ax.spines.values():
        spine.set_visible(False)
    disk = Circle((0, 0), 1.0, fill=False, edgecolor="#d9d3c7", linewidth=1.0, linestyle=(0, (3, 2)), zorder=1)
    ax.add_patch(disk)
    ax.scatter([0], [0], marker="*", s=160, color=INK, zorder=5)
    accepted_x = []
    accepted_y = []
    alerted_x = []
    alerted_y = []
    idle_x = []
    idle_y = []
    for person in payload["responders"]:
        alert_at = person["alert"]
        notified = person["alerted"] and alert_at is not None and t + 1e-9 >= alert_at
        if person["accepted"] and notified:
            move = person["move"] if person["move"] is not None else 0.0
            arrive = person["arrive"] if person["arrive"] is not None else move
            if t >= arrive:
                x, y = 0.0, 0.0
            elif t >= move and arrive > move:
                progress = (t - move) / (arrive - move)
                progress = float(np.clip(progress, 0.0, 1.0))
                x = (1.0 - progress) * person["x"]
                y = (1.0 - progress) * person["y"]
            else:
                x, y = person["x"], person["y"]
            accepted_x.append(x)
            accepted_y.append(y)
        elif notified:
            alerted_x.append(person["x"])
            alerted_y.append(person["y"])
        else:
            idle_x.append(person["x"])
            idle_y.append(person["y"])
    if idle_x:
        ax.scatter(idle_x, idle_y, s=28, color="#c5ced6", zorder=3)
    if alerted_x:
        ax.scatter(alerted_x, alerted_y, s=42, color="#c56a32", zorder=4)
    if accepted_x:
        ax.scatter(accepted_x, accepted_y, s=54, color="#1f6b4a", zorder=4)
    amb_t = float(payload["tAmbulance"])
    if amb_t <= 1e-9 or t >= amb_t:
        ax_x, ax_y = 0.0, 0.0
    else:
        progress = float(np.clip(t / amb_t, 0.0, 1.0))
        ax_x = (1.0 - progress) * payload["ambulance"]["x"]
        ax_y = (1.0 - progress) * payload["ambulance"]["y"]
    ax.scatter([ax_x], [ax_y], marker="s", s=55, color="#8e2f2f", zorder=5)
    source = {"responder": "volunteer", "ambulance": "ambulance", "tie": "tie"}.get(payload["firstSource"], payload["firstSource"])
    ax.set_title(title, loc="left", fontsize=12, color=INK, pad=8)
    ax.text(
        0.0,
        -1.16,
        f"t = {t:.1f} min    first {payload['tFirst']:.1f} min ({source})    alerted {payload['alerted']}",
        ha="center",
        va="center",
        fontsize=8,
        color=MUTED,
    )
    ax.text(0.0, 1.08, "dashed circle: 1 km", ha="center", va="bottom", fontsize=7, color="#a39e93")


def _motion_score(payload: dict, t: float) -> float:
    """Prefer frames where accepted responders are part-way to the incident."""
    score = 0.0
    for person in payload["responders"]:
        if not person["accepted"] or person["alert"] is None or t < person["alert"]:
            continue
        move = 0.0 if person["move"] is None else float(person["move"])
        arrive = move if person["arrive"] is None else float(person["arrive"])
        if arrive <= move or not (move <= t < arrive):
            continue
        progress = (t - move) / (arrive - move)
        score += 1.0 - abs(progress - 0.45)
    return score


def _legend_row(fig) -> None:
    handles = [
        Line2D([0], [0], marker="o", color="none", markerfacecolor="#c5ced6", markersize=8, label="Not yet alerted"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor="#c56a32", markersize=8, label="Alerted, declined"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor="#1f6b4a", markersize=8, label="Accepted"),
        Line2D([0], [0], marker="s", color="none", markerfacecolor="#8e2f2f", markersize=7, label="Ambulance"),
        Line2D([0], [0], marker="*", color="none", markerfacecolor=INK, markersize=12, label="Incident"),
    ]
    fig.legend(handles=handles, loc="lower center", ncol=5, bbox_to_anchor=(0.5, 0.01), fontsize=8)


def render_spatial_gifs(urban: dict) -> None:
    policies = urban["policies"]
    overview = next(item for item in policies if item["policy"] == "HeartRunner")
    t_end = max(item["tAmbulance"] for item in policies + [overview])
    t_end = max(t_end, max((person["arrive"] or 0) for item in policies for person in item["responders"]))
    t_end = float(t_end) + 0.6
    times = np.linspace(0.0, t_end, 56)

    frames = []
    for t in times:
        fig, ax = plt.subplots(figsize=(7.2, 6.5))
        fig.patch.set_facecolor(PAPER)
        _draw_incident(ax, overview, float(t), f"{overview['display']}  ·  one urban incident")
        _legend_row(fig)
        fig.tight_layout(rect=(0, 0.06, 1, 1))
        frames.append(_fig_image(fig, dpi=100))
    _save_gif(frames, GIF / "simulation_overview.gif", 90)
    hero_index = max(range(len(times)), key=lambda i: _motion_score(overview, float(times[i])))
    frames[hero_index].save(FIG / "hero_simulation.png", optimize=True)
    print(f"  wrote {(FIG / 'hero_simulation.png').relative_to(ROOT)} (frame {hero_index})")

    frames = []
    for t in times:
        fig, axes = plt.subplots(1, 3, figsize=(12.0, 4.7))
        fig.patch.set_facecolor(PAPER)
        for ax, payload in zip(axes, policies):
            _draw_incident(ax, payload, float(t), payload["display"])
        _legend_row(fig)
        fig.suptitle(
            f"Urban · {urban['responders']} responders · acceptance tier 3 · seed {urban['seed']}",
            fontsize=12,
            color=INK,
            y=0.98,
        )
        fig.tight_layout(rect=(0, 0.08, 1, 0.94))
        frames.append(_fig_image(fig, dpi=100))
    _save_gif(frames, GIF / "alert_rule_comparison.gif", 90)
    still_index = max(range(len(times)), key=lambda i: sum(_motion_score(item, float(times[i])) for item in policies))
    frames[still_index].save(FIG / "comparison_still.png", optimize=True)
    print(f"  wrote {(FIG / 'comparison_still.png').relative_to(ROOT)}")


def render_density_gif(means: pd.DataFrame) -> None:
    part = means[(means["acceptance_label"] == "acc_v3") & (means["speed_label"] == "baseline")]
    frames = []
    reveal_steps = [1, 2, 3, 4, 5, 5, 5, 5]
    for shown in reveal_steps:
        fig, axes = plt.subplots(1, 2, figsize=(10.2, 4.2), layout="constrained")
        fig.patch.set_facecolor(PAPER)
        for ax, env in zip(axes, ["urban", "rural"]):
            _quiet(ax)
            env_df = part[part["environment"] == env]
            for policy in POLICY_ORDER:
                series = env_df[env_df["policy"] == policy].set_index("density_label").reindex(DENSITY_ORDER)
                _series(ax, np.arange(shown), series["cfr_beats_ems"].to_numpy()[:shown], policy)
            ax.set_xlim(-0.25, 4.25)
            ax.set_ylim(-0.04, 1.06)
            ax.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
            ax.set_yticklabels(["0", "0.25", "0.50", "0.75", "1"])
            ax.set_xticks(np.arange(5))
            ax.set_xticklabels(DENSITY_LABELS)
            ax.set_title(env.capitalize(), pad=8)
            ax.set_ylabel("Volunteer before EMS" if env == "urban" else "")
            ax.set_xlabel("Responder density")
        handles, labels = axes[0].get_legend_handles_labels()
        _legend(fig, handles, labels, ncol=4)
        frames.append(_fig_image(fig, dpi=110))
    _save_gif(frames, GIF / "density_results.gif", 700)


def _write_traces(scenarios: dict) -> None:
    payload = {
        "note": (
            "One simulated incident per environment. Locations share a seed because distance "
            "is sampled before the alert rule. Acceptance draws are consumed inside each rule, "
            "so they are not paired across rules. Not an average over the thesis grid."
        ),
        "scenarios": scenarios,
    }
    text = "window.CFR_TRACES = " + json.dumps(payload, separators=(",", ":")) + ";\n"
    path = ASSETS / "traces.js"
    path.write_text(text, encoding="utf-8")
    print(f"  wrote {path.relative_to(ROOT)} ({path.stat().st_size / 1e3:.0f} KB)")


def _write_summary(reference: pd.DataFrame, main_means: pd.DataFrame, travel_means: pd.DataFrame, scenarios: dict) -> None:
    def records(frame: pd.DataFrame) -> list[dict]:
        rows = []
        ordered = _ordered(frame) if "policy" in frame else frame
        for _, row in ordered.iterrows():
            rows.append(
                {
                    "environment": row["environment"],
                    "policy": row["policy"],
                    "display": DISPLAY[row["policy"]],
                    "firstArrivalMin": round(float(row["first_arrival_time"]), 3),
                    "within6Min": round(float(row["coverage_6"]), 3),
                    "alerts": round(float(row["num_alerted"]), 3),
                    "accepted": round(float(row["num_accepted"]), 3),
                    "redundant": round(float(row["num_redundant"]), 3),
                    "volunteerBeforeEms": round(float(row["cfr_beats_ems"]), 3),
                    "nRuns": int(row["n_runs"]),
                }
            )
        return rows

    main_arrival = _win_shares(main_means, "first_arrival_time", higher_is_better=False)
    main_cfr = _win_shares(main_means, "cfr_beats_ems", higher_is_better=True)
    travel_arrival = _win_shares(travel_means, "first_arrival_time", higher_is_better=False)
    travel_cfr = _win_shares(travel_means, "cfr_beats_ems", higher_is_better=True)
    summary = {
        "referenceDefinition": (
            "Urban and rural, density low, acceptance tier acc_v3, speed baseline, "
            "EMS preset 5_10. Each cell is the mean of 100 replications of 1,000 incidents."
        ),
        "reference": records(reference),
        "wins": {
            "mainFirstArrival": main_arrival,
            "mainVolunteerBeforeEms": main_cfr,
            "travelFirstArrival": travel_arrival,
            "travelVolunteerBeforeEms": travel_cfr,
        },
        "traces": {
            env: {
                "seed": scenarios[env]["seed"],
                "density": scenarios[env]["density"],
                "responders": scenarios[env]["responders"],
                "policies": [
                    {
                        "policy": item["policy"],
                        "tFirst": item["tFirst"],
                        "tAmbulance": item["tAmbulance"],
                        "alerted": item["alerted"],
                        "accepted": item["accepted"],
                        "firstSource": item["firstSource"],
                    }
                    for item in scenarios[env]["policies"]
                ],
            }
            for env in scenarios
        },
    }
    path = ASSETS / "summary.json"
    path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"  wrote {path.relative_to(ROOT)}")
    print(json.dumps(summary["wins"], indent=2))


def main() -> None:
    _style()
    _require_results()
    for folder in (FIG, GIF, DATA):
        folder.mkdir(parents=True, exist_ok=True)
    print("Loading run-level results...")
    main_df, travel_df = _load()
    main_means = _flatten_means(main_df)
    travel_means = _flatten_means(travel_df)
    reference = _reference(main_means)
    _verify(reference)
    main_means.to_csv(DATA / "scenario_means_main.csv", index=False)
    travel_means.to_csv(DATA / "scenario_means_travel.csv", index=False)
    reference.to_csv(DATA / "baseline_reference.csv", index=False)
    print("  wrote scenario mean tables")
    print("Plotting...")
    plot_baseline_arrival(reference)
    plot_baseline_volunteer(reference)
    plot_tradeoff(reference)
    plot_density(main_means)
    plot_travel(travel_means)
    plot_coverage(reference)
    plot_acceptance_heatmap(main_means)
    print("Choosing illustration incidents...")
    scenarios = choose_traces()
    _write_traces(scenarios)
    _write_summary(reference, main_means, travel_means, scenarios)
    print("Rendering GIFs...")
    render_spatial_gifs(scenarios["urban"])
    render_density_gif(main_means)
    print("Done.")


if __name__ == "__main__":
    main()
