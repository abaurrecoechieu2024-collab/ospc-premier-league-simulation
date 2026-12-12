# Instructions for AI coding agents

**Rule (from the instructor): whenever you change code, commands or results, update README.md.**
Code that does not run from the README scores 0, so every command in it must match the
code and the `slurm/` scripts. Do it in the same commit as the change.

## Repository orientation
- Premier League 2026/27 Monte Carlo (title, top 4, top 6, relegation) on the course Slurm cluster.
- `src/`: `baseline.py` (sequential), `pool.py` (process pool), `array_task.py` + `merge_array.py`
  (Slurm job arrays); shared code in `data.py`, `fixtures.py`, `strengths.py`, `simulate.py`, `table.py`.
- `slurm/`: one batch script per experiment; `slurm/quick_test.sbatch` is the 5-minute check.
- `tests/`: run `python -m pytest -q` from the repository root.
- `results/`: raw outputs by Slurm job ID. Never edit or delete recorded results.

## Must hold
- Every version produces exactly the same `counts.csv` for the same `--seasons`,
  `--batch-size` and `--seed` (fixed batches, one `SeedSequence.spawn` stream per batch).
  Never tie the batch size or the random streams to the number of workers.
- Snapshot is frozen at `--as-of 2026-11-14`; do not re-download `data/raw/E0_2627.csv`.
- Cluster: `export PATH=/data/software/envs/ospc/bin:$PATH`; never run code on the login node;
  per-account limits are 64 CPUs, 4 running jobs, 8 submitted jobs (each array task is a job).
- Timings for the report come only from `sbatch` jobs, 5 repetitions per configuration.
