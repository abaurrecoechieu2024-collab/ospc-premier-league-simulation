# Cluster jobs

One batch script per experiment. Submit from the repository root with `sbatch slurm/<script>`.
Every script sets `PATH=/data/software/envs/ospc/bin:$PATH` and `OMP_NUM_THREADS=1`.
Most take a `SEASONS=<n>` override, e.g. `SEASONS=200000 sbatch slurm/baseline.sbatch`.

| Script | What it runs | Resources |
|---|---|---|
| `quick_test.sbatch` | tests + 20,000 seasons with baseline, pool and array tasks; checks equal counts | 4 CPUs, 10 min limit |
| `baseline.sbatch` | baseline, 5 repetitions (default 10,000 seasons) | 2 CPUs, 1 h |
| `characterize.sbatch` | baseline, 1,000,000 seasons, under `/usr/bin/time -v` | 2 CPUs, 30 min |
| `profile.sbatch` | cProfile and line_profiler of the baseline | 2 CPUs, 20 min |
| `strong_pool.sbatch` | tests, then baseline (1 worker) and pool (2–64 workers), 5 repetitions, 10,000,000 seasons | 64 CPUs, 3 h |
| `array_test.sbatch` | 4-task job array (default 100,000 seasons); merge with `python -m src.merge_array` | 4 × 2 CPUs, 10 min |
| Same `array_test.sbatch` for Person D's full-size experiment | `sbatch --array=0-7%4 --export=ALL,SEASONS=10000000 slurm/array_test.sbatch`; merge and summarize as in [`docs/PERSON_D_JOB_ARRAYS.md`](../docs/PERSON_D_JOB_ARRAYS.md) | 8 tasks × 2 logical CPUs, at most 4 concurrent; 10M seasons |

Limits per account: 64 CPUs, 4 running and 8 submitted jobs; each array task counts as one job.
