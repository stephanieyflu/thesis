"""Run a small community-first-responder simulation and print a summary.

The thesis grid is 2 environments x 5 densities x 6 acceptance tiers x 100
replications x 1,000 incidents x 7 alert rules. This entry point runs a few
replications of one scenario so the model can be checked without that workload.

Examples
--------
python thesis_tools/run_demo.py
python thesis_tools/run_demo.py --environment rural --density low --events 80 --runs 5
python thesis_tools/run_demo.py --gif results/demo_trace.gif
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.cfr_sim.experiment_grid import (  # noqa: E402
    THESIS_ACCEPTANCE_SCENARIOS,
    THESIS_DENSITIES_BY_ENV,
    THESIS_EMS_PRESETS,
)
from src.cfr_sim.policies import CFR_POLICIES  # noqa: E402
from src.cfr_sim.simulation import run_simulation  # noqa: E402

DEFAULT_POLICIES = [
    "HeartRunner",
    "GoodSAM",
    "PulsePoint_and_myResponder",
    "EMS only",
]


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--environment", choices=["urban", "rural"], default="urban")
    parser.add_argument(
        "--density",
        default="mid_low",
        help="Density label from the thesis grid (default: mid_low). Ignored if --responders is set.",
    )
    parser.add_argument(
        "--responders",
        type=int,
        default=None,
        help="Override the responder count for this environment's density label.",
    )
    parser.add_argument(
        "--acceptance",
        default="acc_v3",
        choices=list(THESIS_ACCEPTANCE_SCENARIOS),
        help="Acceptance tier. acc_v3 is the thesis reference tier.",
    )
    parser.add_argument(
        "--ems-preset",
        default="5_10",
        choices=list(THESIS_EMS_PRESETS),
        help="Ambulance-time preset. 5_10 is the preset reported in the thesis.",
    )
    parser.add_argument("--events", type=int, default=50, help="OHCA incidents per replication.")
    parser.add_argument("--runs", type=int, default=3, help="Monte Carlo replications.")
    parser.add_argument(
        "--policy",
        action="append",
        dest="policies",
        default=None,
        help="Alert rule to run. Repeat for several. Default: a short comparison set.",
    )
    parser.add_argument("--seed", type=int, default=123456, help="Base seed. Replication r uses seed+r.")
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Optional CSV path for event-level rows.",
    )
    parser.add_argument(
        "--gif",
        type=Path,
        default=None,
        help="Optional path for a single-incident GIF of the first policy (uses the built-in animator).",
    )
    args = parser.parse_args()
    if args.events < 1:
        parser.error("--events must be at least 1")
    if args.runs < 1:
        parser.error("--runs must be at least 1")
    if args.responders is not None and args.responders < 1:
        parser.error("--responders must be at least 1")
    return args


def _resolve_responders(args: argparse.Namespace) -> int:
    density_map = THESIS_DENSITIES_BY_ENV[args.environment]
    if args.density not in density_map:
        known = ", ".join(density_map)
        raise SystemExit(
            f"Unknown density {args.density!r} for {args.environment}. Choose one of: {known}."
        )
    if args.responders is not None:
        return int(args.responders)
    return int(density_map[args.density])


def _print_table(rows: list[dict]) -> None:
    headers = [
        ("policy", 28),
        ("t_first_min", 12),
        ("p_within_6min", 14),
        ("alerts", 8),
        ("accepted", 9),
        ("volunteer_before_ems", 20),
    ]
    line = "  ".join(f"{name:>{width}}" if name != "policy" else f"{name:<{width}}" for name, width in headers)
    print("\n" + line)
    print("-" * len(line))
    for row in rows:
        cells = [
            f"{row['policy']:<28}",
            f"{row['t_first_min']:>12.3f}",
            f"{row['p_within_6min']:>14.3f}",
            f"{row['alerts']:>8.2f}",
            f"{row['accepted']:>9.2f}",
            f"{row['volunteer_before_ems']:>20.3f}",
        ]
        print("  ".join(cells))
    print(
        "\nMeans are over the incidents in this demo, pooled across replications. "
        "They are not the thesis reference-scenario estimates."
    )


def main() -> None:
    args = _parse_args()
    policies = args.policies or list(DEFAULT_POLICIES)
    unknown = [name for name in policies if name not in CFR_POLICIES]
    if unknown:
        known = ", ".join(CFR_POLICIES)
        raise SystemExit(f"Unknown policy {unknown[0]!r}. Choose from: {known}.")

    n_resp = _resolve_responders(args)
    acceptance = THESIS_ACCEPTANCE_SCENARIOS[args.acceptance]
    ems = THESIS_EMS_PRESETS[args.ems_preset][args.environment]
    print(
        f"Demo  env={args.environment}  responders={n_resp}  "
        f"acceptance={args.acceptance}  EMS mean={ems['mean']:.0f} min (std {ems['std']:.0f})  "
        f"events={args.events}  runs={args.runs}"
    )

    import pandas as pd

    frames = []
    for run_id in range(1, args.runs + 1):
        seed = int(args.seed) + run_id
        for policy in policies:
            frame = run_simulation(
                policy_name=policy,
                env_name=args.environment,
                num_responders=n_resp,
                total_events=args.events,
                ambulance_mean=float(ems["mean"]),
                ambulance_std=float(ems["std"]),
                acceptance_cfg=acceptance,
                seed=seed,
                distance_mode="uniform_1km",
                max_distance_km=1.0,
                return_event_level=True,
            )
            frame = frame.copy()
            frame["policy"] = policy
            frame["run_id"] = run_id
            frame["seed"] = seed
            frames.append(frame)
            print(f"  finished {policy}  run {run_id}/{args.runs}  seed {seed}")

    combined = pd.concat(frames, ignore_index=True)
    if args.output is not None:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        combined.to_csv(args.output, index=False)
        print(f"Wrote {len(combined):,} event rows to {args.output}")

    rows = []
    for policy, group in combined.groupby("policy", sort=False):
        rows.append(
            {
                "policy": policy,
                "t_first_min": float(group["first_arrival_time"].mean()),
                "p_within_6min": float(group["success"].mean()),
                "alerts": float(group["num_alerted"].mean()),
                "accepted": float(group["num_accepted"].mean()),
                "volunteer_before_ems": float(group["cfr_beats_ems"].mean()),
            }
        )
    rows.sort(key=lambda row: row["t_first_min"])
    _print_table(rows)

    if args.gif is not None:
        from src.cfr_sim.analysis import animate_event_trace
        from src.cfr_sim.simulation import run_single_event_trace

        trace = run_single_event_trace(
            policy_name=policies[0],
            env_name=args.environment,
            num_responders=n_resp,
            ambulance_mean=float(ems["mean"]),
            ambulance_std=float(ems["std"]),
            acceptance_cfg=acceptance,
            seed=int(args.seed) + 1,
            distance_mode="uniform_1km",
            max_distance_km=1.0,
        )
        args.gif.parent.mkdir(parents=True, exist_ok=True)
        animate_event_trace(
            trace,
            num_frames=48,
            fps=8,
            dpi=100,
            save_path=str(args.gif),
            show=False,
        )
        print(f"Wrote single-incident GIF for {policies[0]} to {args.gif}")


if __name__ == "__main__":
    try:
        main()
    except ModuleNotFoundError as exc:
        missing = getattr(exc, "name", None) or str(exc)
        raise SystemExit(
            f"Missing dependency ({missing}). From the repository root, create a virtual "
            "environment and run: pip install -r requirements.txt"
        ) from exc
