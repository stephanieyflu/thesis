# Technical notes

These notes describe the model that actually runs. Parameter values match `src/cfr_sim/config.py` and `src/cfr_sim/experiment_grid.py`. The figures on the project page were checked against the thesis baseline table.

## Architecture

```mermaid
flowchart TD
  subgraph oneIncident [One incident]
    D[Sample distances on a 1 km disk]
    R[Alert rule]
    A[Bernoulli acceptance cached for the incident]
    T[Mobilization delay and travel time]
    E[Log-normal ambulance time]
    M[First arrival and burden metrics]
    D --> R --> A --> T --> M
    E --> M
  end
  oneIncident --> Rep[1,000 incidents in a replication]
  Rep --> Cell[Mean over 1,000 replications]
```

`run_simulation` is the experiment kernel. `run_experiment_grid` loops over environment, density, EMS, speed, acceptance, and replication, with a deterministic seed per cell. `run_single_event_trace` runs one incident and returns coordinates for animation. The trace adds `alert_time_min`. Arrival times are computed with the same expressions as the experiment kernel.

`environment.py` constructs a SimPy environment and returns empty results. Nothing in the thesis grid imports it. Do not install SimPy to reproduce the experiments.

## Alert rules

All distances are kilometres. In the reported runs every responder is CPR-capable, so a CPR filter does not remove anyone.

| Rule | Who is notified | Staging in `run_simulation` |
| --- | --- | --- |
| Mobile Lifesaver | Nearest 10 | All at t = 0 |
| Heartrunner | Nearest 30 who are within 1.3 km | All at t = 0 |
| PulsePoint / myResponder | Everyone within 0.4 km | All at t = 0 |
| Momentum | CPR-trained responders within `min(0.1 × 6, 2) = 0.6` km | All at t = 0. The 6 minutes are a constant, not the sampled ambulance time |
| Hartslagnu | CPR-trained responders within 0.75 km, nearest first | One person every 0.5 min until 5 have accepted or 10 min have passed |
| GoodSAM | Up to 3 CPR-trained responders within 0.3 km, then others within 3.0 km | First group at t = 0. If none of them has accepted by 0.5 min, further groups of 3 every 0.5 min until one acceptance or 10 min |
| EMS only | Nobody | - |
| Random | Up to 10 available responders, uniform | Implemented. Excluded from the thesis grids by default |

`policies.py` also contains `static_policy` and `dynamic_policy`. They are not in `CFR_POLICIES` and are not part of the grid.

Inside a 1 km disk, Heartrunner’s 1.3 km cap does not bind. It alerts the nearest 30, or the whole pool if the pool is smaller. Mobile Lifesaver alerts 10, or the whole pool if the pool is smaller. That is why the two rules tie in the low-density cells: urban low has 10 responders, rural low has 3.

GoodSAM’s second radius is 3 km, which also covers the whole disk. The staging, not the outer radius, is what limits the alerts.

## Experiment configuration

Main grid, from `thesis_main_grid_kwargs`:

- environments: urban, rural
- densities: the five counts in the table below
- acceptance: `acc_v1` … `acc_v6`
- speed: baseline factor 1
- EMS: the active preset, `5_10` for the reported figures
- distance mode: `uniform_1km`, radius 1 km

Travel grid, from `thesis_travel_sensitivity_kwargs`:

- same densities and EMS preset
- acceptance fixed at `acc_v3`
- speed factors 0.60, 0.80, 1.00, 1.20, 1.40

| Label | Urban responders | Rural responders | CPR acceptance band |
| --- | ---: | ---: | --- |
| Low / tier 1 | 10 | 3 | [0.06, 0.10] |
| Mid-low / tier 2 | 25 | 8 | [0.16, 0.20] |
| Medium / tier 3 | 50 | 15 | [0.26, 0.30] |
| Mid-high / tier 4 | 75 | 22 | [0.36, 0.40] |
| High / tier 5 | 100 | 30 | [0.46, 0.50] |
| Tier 6 | - | - | [0.56, 0.60] |

The two columns share a row only to save space. Density labels and acceptance tiers are separate factors.

Each responder draws an acceptance probability uniformly from the band, then accepts or declines with that probability. The decision is cached so the rule and the travel step see the same answer.

Speed is a normal draw truncated below 1 km/h. Urban baseline is mean 6.5, standard deviation 1.2. Rural baseline is mean 8.3, standard deviation 1.0. A travel factor multiplies both the mean and the standard deviation. Travel time is distance in km divided by speed in km/min.

Ambulance time is log-normal with the preset’s marginal mean and standard deviation. Preset `5_10` is urban 5 ± 2 min and rural 10 ± 3 min. `10_15` and `15_20` are defined and were not used for the figures in `docs/assets/`.

Mobilization delay is log-normal on the second scale with location `ln(60)` and scale 0.5, divided by 60 to convert to minutes. The median is one minute. There is no extra view-or-decision delay in the current kernel. `THESIS_RETROACTIVE_SUBTRACT_LEGACY_DECISION_DELAY` is false.

The reported grids used 1,000 replications. `SIM_RUNS` in `config.py` is 100 and is the default of `run_thesis_slice.py` when `--num-runs` is omitted. The shell runner defaults `NUM_RUNS` to 1000.

## Outcome metrics

For each incident:

| Field | Definition |
| --- | --- |
| `first_arrival_time` | Minimum of accepted volunteer arrivals and the ambulance time, in minutes |
| `success` | `first_arrival_time <= 6` |
| `coverage_5` | `first_arrival_time <= 5`. Run-level files also store coverage at 6, 7, 8, 9, and 10 minutes |
| `cfr_beats_ems` | A volunteer arrival exists and is strictly earlier than the ambulance |
| `num_alerted` | Size of the notified set |
| `num_accepted` | Number of notified responders who accept and are assigned a travel time |
| `num_redundant` | Accepted volunteer arrivals strictly later than the first arrival. If the ambulance is first, later volunteers count as redundant |

Cell-level figures are means of the per-replication means. The reference numbers in the README were checked, to three decimal places, against the thesis baseline table and against `results_final/.../baseline_policy_environment_summary_main.csv`.

“Best cell” counts in the README include ties. Heartrunner matches the best mean first arrival in 47 of 60 main-grid cells. In 34 of those it is the only rule at that mean. In 13 it ties Mobile Lifesaver.

## Reproducing results

From the repository root, with the virtual environment activated:

```powershell
python thesis_tools/run_demo.py
```

That command is the one to use to confirm the install. It does not reproduce the thesis table. The printed warning says so.

To reproduce a reported slice:

```powershell
$env:THESIS_EMS_PRESET = "5_10"
python thesis_tools/run_thesis_slice.py --environment urban --mode main --num-runs 1000 --density low
```

`--density low` is one regime, six acceptance tiers, 1,000 replications. It is still a long run. The full main grid drops `--density`. Outputs land under `results/thesis_archetype_grid/` unless `--results-folder` is set.

`generate_portfolio_assets.py` reads:

- `results_final/run_level_for_slides_main_thesis_archetype_grid_ems5_10.csv`
- `results_final/run_level_for_slides_travel_thesis_archetype_grid_ems5_10.csv`

If those files are absent the script exits. It does not invent a replacement grid. It writes figures, GIFs, `docs/assets/traces.js`, and the scenario-mean CSVs. The script also checks that the reference slice still matches the thesis table, and stops if it does not.

Illustration incidents are chosen by a fixed search over seeds 1 through 40. The current choice is urban mid-low (25 responders), seed 2, and rural medium (15 responders), seed 3, both at acceptance tier 3 and EMS preset 5/10. Rerunning the script repeats that search.

## Modelling assumptions

- The disk radius does not differ by archetype. Urban versus rural is pool size, speed, and ambulance time.
- Distance sampling is `r = R √U` with `U` uniform on (0, 1), which is uniform over the area of the disk. A uniform radius would pile responders near the centre.
- The GIF bearing is `Generator(seed + id)`. It does not enter the travel-time formula.
- Phased rules can stop before the outer set is exhausted. A simultaneous reading of the same rule would notify more people.
- The rest time on `Responder.assign_task` does not affect results, because the next incident resets `busy_until` to zero.
- No clinical survival model is attached. The outcomes are times and counts, not predicted survival probabilities.

## What is not implemented

Operational calibration, road routing, AED tasks, mixed training levels in the reported mix, time-varying availability, dependence between incidents, and an optimizer that chooses the alert set. The thesis discusses these as future work.
