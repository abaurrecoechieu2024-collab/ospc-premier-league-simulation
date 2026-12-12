# Experiment results

Raw outputs of cluster batch jobs, one folder per experiment and Slurm job ID. Do not edit
recorded results; add a new job folder instead.

| Folder | Job | What |
|---|---|---|
| `strong_pool/job-45004/` | 45004 | strong scaling, 10,000,000 seasons, 1–64 workers, 5 repetitions (`scaling.csv`, batch timings) |
| `strong_pool/job-30371/` | 30371 | strong scaling, 2,000,000 seasons, 1–32 workers |
| `array/job-30256/` | 30256 | 4-task job array, 100,000 seasons, merged counts equal to `array/baseline-100k/` |
| `characterize/` | 29781 | baseline 1,000,000 seasons, `/usr/bin/time -v` |
| `profile/job-30261/` | 30261 | cProfile and line_profiler |
| `exploratory/` | | early small runs, not for the report |
| `backtest-weekly*.csv` | | model backtests (see `docs/VALIDATION.md`) |
| `plots/` | | figures made by `notebooks/scaling.ipynb` |

Each run's `timing.csv` has one row: version, workers, seasons, batch size, seed, repetition,
loading/fitting/simulation/writing seconds, node, Slurm job ID, date and node load
(1-minute load average just before the simulation).
