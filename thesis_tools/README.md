# Thesis Tools

Canonical scripts for final thesis reproducibility.

## Portfolio and demo

- Short simulation that prints a table: `python thesis_tools/run_demo.py`
- Rebuild the project-page figures from cached run-level CSVs: `python thesis_tools/generate_portfolio_assets.py`

The demo does not reproduce the thesis tables. Figure generation expects the run-level files under `results_final/` and checks the reference slice against the thesis baseline table.

## Most-used commands

- Run all cached/final batches (main + travel):
  - `bash thesis_tools/run_all_thesis_parallel_all_ems_results_final.sh`
- Regenerate publication figures from cached results:
  - `python thesis_tools/generate_slides_plots.py --results-root results_final --thesis-subdir thesis_archetype_grid_ems5_10 --ems-preset 5_10 --mode both`
- Monitor progress:
  - `python thesis_tools/watch_thesis_progress.py`
