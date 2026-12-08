# A Simulation Approach to Comparing and Optimizing Alert Rules in Community First Responder Systems for OHCA

A discrete-event simulation that compares community first responder alert rules for out-of-hospital cardiac arrest.

When someone has a cardiac arrest outside hospital, the minutes before CPR starts matter. Phone-based responder systems can notify nearby volunteers, but the system has to decide who is notified. This project simulates that decision. It compares rules used by published systems — nearest-k, fixed radius, and staged search — across urban and rural archetypes, responder density, volunteer acceptance, and travel speed.

The experiments are comparative. They are not a forecast for a particular city.

[![Python 3.11](https://img.shields.io/badge/Python-3.11-1f3b5c)](requirements.txt)
[![University of Toronto](https://img.shields.io/badge/University%20of%20Toronto-ESC499-1f3b5c)](docs/index.html)

Undergraduate thesis, University of Toronto Engineering Science (ESC499), April 2026. Stephanie Lu. Supervisor: Timothy C. Y. Chan.

Project page: [docs/index.html](docs/index.html) · Notes: [docs/technical.md](docs/technical.md)

## Demo

Three views of the same model. The maps are single simulated incidents. The chart is the thesis grid.

**One incident under Heartrunner.** Responders sit on the 1 km sampling disk. Orange means alerted and declined. Green means accepted. The square is the ambulance.

![GoodSAM simulation overview](docs/assets/gifs/simulation_overview.gif)

**Three rules, one set of locations.** Heartrunner notifies a large nearest set. GoodSAM starts with a few people inside 300 m and can widen. PulsePoint / myResponder notifies only inside 400 m. Acceptance draws are taken inside each rule, so the accept/decline marks are not paired across panels.

![Alert-rule comparison](docs/assets/gifs/alert_rule_comparison.gif)

**Volunteer-before-EMS probability as density increases.** Acceptance tier 3, baseline speed, EMS preset 5/10. The flat line is EMS only.

![Density results](docs/assets/gifs/density_results.gif)

Static versions of the result figures are in [`docs/assets/figures/`](docs/assets/figures/).

## Research question

Out-of-hospital cardiac arrest (OHCA) is a cardiac arrest that occurs away from a hospital. Survival depends on how quickly CPR and defibrillation begin. Community first responder (CFR) systems register volunteers in a mobile app and alert some of them when a suspected arrest is reported. An ambulance is dispatched at the same time.

The design choice is the alert rule: how many volunteers to notify, from how far, and whether to widen the search if nobody accepts. Notifying more people can shorten the wait. It also spends volunteer attention and produces arrivals after someone is already on scene.

The simulation evaluates rules inspired by Mobile Lifesaver, Heartrunner, GoodSAM, Hartslagnu, Momentum, and PulsePoint / myResponder, plus an EMS-only baseline. For each incident it records:

- time to first arrival, volunteer or ambulance
- whether that arrival is within 6 minutes
- whether a volunteer arrives before EMS
- how many people were alerted, how many accepted, and how many arrived after the first arrival

## Simulation architecture

```mermaid
flowchart TD
  A[Fixed number of independent incidents] --> B[Sample distance uniformly in a 1 km disk]
  B --> C[Alert rule selects who is notified]
  C --> D[One Bernoulli acceptance per notified responder]
  D --> E[Log-normal mobilization delay plus distance over speed]
  F[Independent log-normal ambulance time] --> G[First arrival is the minimum]
  E --> G
  G --> H[Per-incident metrics]
  H --> I[Mean across 1,000 incidents and 1,000 replications]
```

Urban and rural runs share the disk. They differ in pool size, walking-speed distribution, and ambulance-time distribution. GoodSAM and Hartslagnu notify in stages. The other rules notify their set at the start of the incident. Availability is reset at every incident, so arrests do not compete for the same responder.

## Experimental design

Reported results use EMS preset `5_10` and the responder mix in `config.py`: every responder is CPR-capable.

| Piece | Value |
| --- | --- |
| Environments | Urban, rural |
| Incidents per replication | 1,000 |
| Replications in the reported grids | 1,000 |
| Main grid | 2 environments × 5 densities × 6 acceptance tiers = 60 cells per rule |
| Travel grid | 2 × 5 densities × 5 speed multipliers = 50 cells per rule, acceptance fixed at tier 3 |
| Rules in the grids | Heartrunner, Mobile Lifesaver, GoodSAM, Hartslagnu, Momentum, PulsePoint / myResponder, EMS only |
| Critical threshold | 6 minutes |
| Distance | Area-uniform in a disk of radius 1 km |
| Mobilization delay | Log-normal in seconds, median 60 s, then converted to minutes |

Responder counts by density label:

| Label | Urban | Rural |
| --- | ---: | ---: |
| Low | 10 | 3 |
| Mid-low | 25 | 8 |
| Medium | 50 | 15 |
| Mid-high | 75 | 22 |
| High | 100 | 30 |

Acceptance tiers draw each CPR responder’s probability uniformly. Tier 1 is [0.06, 0.10]. Each later tier starts 0.10 higher. Tier 3, the reference tier, is [0.26, 0.30]. Travel multipliers are 0.60, 0.80, 1.00, 1.20, and 1.40, applied to the mean and standard deviation of speed.

Baseline speeds are 6.5 ± 1.2 km/h urban and 8.3 ± 1.0 km/h rural, truncated below 1 km/h. Ambulance marginal moments for preset `5_10` are 5 ± 2 min urban and 10 ± 3 min rural. Presets `10_15` and `15_20` exist in `experiment_grid.py` and were not the source of the figures in this README.

`config.py` sets `SIM_RUNS = 100`. The shell runner that produced the reported grids defaults to 1,000 replications. A slice run without `--num-runs` follows `SIM_RUNS`.

## Results and findings

The reference slice is low density, acceptance tier 3, baseline speed, EMS preset 5/10. Each number is the mean of 1,000 replications of 1,000 incidents. The same values are in the thesis baseline table.

| Rule | Urban first arrival | Urban within 6 min | Urban alerts | Urban volunteer first | Rural first arrival | Rural within 6 min | Rural alerts | Rural volunteer first |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Heartrunner | 4.495 min | 0.838 | 10.000 | 0.250 | 8.124 min | 0.239 | 3.000 | 0.427 |
| Mobile Lifesaver | 4.495 | 0.838 | 10.000 | 0.250 | 8.124 | 0.239 | 3.000 | 0.427 |
| GoodSAM | 4.496 | 0.838 | 6.878 | 0.248 | 8.119 | 0.240 | 2.962 | 0.427 |
| Hartslagnu | 4.508 | 0.838 | 5.621 | 0.241 | 8.554 | 0.236 | 1.686 | 0.295 |
| Momentum | 4.538 | 0.836 | 3.598 | 0.224 | 8.893 | 0.216 | 1.079 | 0.206 |
| PulsePoint / myResponder | 4.640 | 0.812 | 1.599 | 0.166 | 9.395 | 0.145 | 0.479 | 0.099 |
| EMS only | 5.000 | 0.748 | 0.000 | 0.000 | 10.001 | 0.056 | 0.000 | 0.000 |

![Mean first-arrival time in the reference scenario](docs/assets/figures/baseline_first_arrival.png)

In the low-density urban cell the volunteer rules beat EMS only by about 0.4 to 0.5 minutes. In the low-density rural cell the better rules beat EMS only by about 1.9 minutes, and a volunteer arrives first on 43% of incidents instead of 25%. Rural arrivals are still much slower in absolute time. With three rural responders, Heartrunner and Mobile Lifesaver alert everyone available, so they tie.

![Alerts against first-arrival time](docs/assets/figures/baseline_tradeoff.png)

Rules that alert more people in this slice have a shorter mean arrival and more redundant arrivals. The urban gaps are small. The rural gaps are easier to see.

![Density sensitivity](docs/assets/figures/density_sensitivity.png)

At tier 3, more responders shorten arrival time for every volunteer rule. EMS only does not change. At high density, Heartrunner’s mean arrival is 2.44 minutes urban and 3.19 minutes rural, with volunteer-first rates of 90% and 99.6%. The 400 m rule is close in that dense urban cell (2.46 minutes, 90%) and still slower in the dense rural cell (4.58 minutes, 75%).

![Travel-speed sensitivity](docs/assets/figures/travel_friction.png)

At medium density and tier 3, Heartrunner’s mean arrival moves from 4.24 to 3.21 minutes urban, and from 6.94 to 4.35 minutes rural, as the speed multiplier goes from 0.6 to 1.4. Ambulance time is not scaled by this factor.

On the main grid, Heartrunner matches the lowest mean first-arrival time in 47 of 60 cells (78.3%), including ties. It is strictly fastest in 34 cells. The other 13 are ties with Mobile Lifesaver, which matches the best mean in 13 of 60 cells (21.7%). On the travel grid the tie-included share is 38 of 50 cells (76.0%). For volunteer-before-EMS, the tie-included shares are 51 of 60 (85.0%) and 40 of 50 (80.0%). PulsePoint / myResponder and EMS only are not the best cell on either metric. These shares match the thesis results chapter, which counts ties as best.

There is no rule that wins every cell. Density, acceptance, travel speed, and the EMS clock all move the comparison.

## Technical implementation

`src/cfr_sim/` is the model.

- `policies.py` implements the alert rules. Momentum uses a fixed predicted ambulance time of 6 minutes, so its radius is 0.6 km. It does not read the sampled ambulance time.
- `simulation.py` runs one replication. GoodSAM and Hartslagnu have phased dispatch there: 0.5-minute steps, stopping by 10 minutes. The single-incident trace used for the GIFs records when each person was notified. That timestamp is not used in the metrics.
- `experiment_grid.py` holds the densities, tiers, EMS presets, and travel factors.
- `utils.py` samples distance, truncated-normal speed, log-normal mobilization delay, and log-normal ambulance time.
- `analysis.py` summarizes runs and can animate one trace.
- `environment.py` is an unused stub. The experiments do not import it, and SimPy is not required.

`thesis_tools/` runs experiments and figures. `generate_slides_plots.py` is the original thesis figure script. `generate_portfolio_assets.py` rebuilds the figures on this page from the cached run-level CSV files.

Seeds in the grid are deterministic. A policy can consume a different number of random draws, so two rules that start from the same seed do not see identical ambulance samples. Comparisons in the tables are across Monte Carlo means, not paired incident by incident.

## Installation and usage

Tested with Python 3.11 on Windows, using the packages pinned in `requirements.txt`.

```powershell
python -m venv .venv-thesis
.\.venv-thesis\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

```bash
python -m venv .venv-thesis
source .venv-thesis/bin/activate
python -m pip install -r requirements.txt
```

On Git Bash for Windows, activate with `source .venv-thesis/Scripts/activate`.

Small demo. Urban mid-low density is 25 responders. This prints means for a short run. Those means are not the thesis table.

```powershell
python thesis_tools/run_demo.py
python thesis_tools/run_demo.py --environment rural --density low --events 80 --runs 5
python thesis_tools/run_demo.py --gif results/demo_trace.gif
```

The full reported grid is large: 60 cells × 7 rules × 1,000 replications × 1,000 incidents on the main grid, and another 50 cells on the travel grid. Event-level CSV files are multiple gigabytes and are gitignored. To regenerate one environment of the main grid at the reported replication count:

```powershell
$env:THESIS_EMS_PRESET = "5_10"
python thesis_tools/run_thesis_slice.py --environment urban --mode main --num-runs 1000
```

Omit `--num-runs` to use `SIM_RUNS` (100). The parallel shell runner is `thesis_tools/run_all_thesis_parallel_all_ems_results_final.sh`. It expects bash and defaults `NUM_RUNS` to 1000.

Rebuild the portfolio figures after those run-level files exist at `results_final/`:

```powershell
python thesis_tools/generate_portfolio_assets.py
```

The original slide figures:

```powershell
python thesis_tools/generate_slides_plots.py --results-root results_final --thesis-subdir thesis_archetype_grid_ems5_10 --ems-preset 5_10 --mode both
```

Scenario-level means used for the README figures are already in `docs/assets/data/`.

## Repository structure

```text
thesis/
├── src/cfr_sim/          # simulation, alert rules, experiment grid
├── thesis_tools/         # demo, grid runner, figure scripts
├── docs/                 # project page for GitHub Pages
│   ├── index.html
│   ├── technical.md
│   └── assets/           # GIFs, figures, scenario-level means
├── report/               # LaTeX thesis (local; gitignored)
├── results_final/        # reported run-level outputs (local; gitignored)
└── requirements.txt
```

`deprecated/` keeps an earlier version of the code. New work should import `src.cfr_sim`.

## Limitations and future work

The model is a controlled comparison, and several things a real system has are absent.

- Incidents are independent. A responder who is busy does not stay busy for the next arrest.
- The pool is one CPR-capable type. The code can represent untrained and professional responders, but the thesis mix sets those shares to zero. AED retrieval is not simulated.
- Travel time is distance divided by speed. There is no road network, building, or vertical delay. Angles in the GIFs are synthetic.
- Acceptance does not depend on distance, time of day, or notification fatigue.
- Named rules are structural versions of published systems, not copies of a vendor implementation. Momentum’s radius does not track the sampled ambulance time.
- `environment.py` is not part of the experiment path.

The thesis discusses, and this repository does not implement: fitting the model to operational alert logs, routing on a real map, mixed responder roles, availability over a shift, and alert rules that choose the notification set by optimization.

## Author and acknowledgements

Stephanie Lu. University of Toronto, ESC499 undergraduate thesis, April 2026.

Supervisor: Timothy C. Y. Chan. The thesis acknowledgements also thank Bradley Hallett, Weiliang Liu, the Applied Optimization Lab, and the ESC499 course staff.

The alert rules are named for published CFR systems so the strategies can be identified. This repository is not affiliated with those systems.
