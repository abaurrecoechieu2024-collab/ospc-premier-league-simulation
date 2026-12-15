# Premier League Season Simulation
**Group 6, Operating Systems and Parallel Computing (IE University, 2026)**
Ana Beatriz Aurrecoechea, Isabella Lizarraga, Armando Hernandez, Theodor-Gabriel David, David Hyeon, Anarella Furoiani.

## What this project does
We estimate, for every team in the 2026/27 Premier League, the probability of winning the
title, finishing in the top 4, finishing in the top 6, and being relegated.

1. **Fit team strengths** from real results (football-data.co.uk, see [data/README.md](data/README.md)):
   Premier League 2023/24 to 2025/26 plus the 2026/27 games played up to the frozen
   snapshot of **14 November 2026** (100 played, 280 left). A season *k* years back weighs 0.5^k.
2. **Monte Carlo:** simulate the 280 remaining matches many times. Goals are Poisson with
   expected goals = league average × attack × opponent defence. Teams are ranked by points,
   goal difference, goals scored, then a seeded random draw.
3. **Count** how often each team finishes in each position (a 20 × 20 table) and turn the
   counts into probabilities.

The number of simulated seasons (`--seasons`) is the workload size. Seasons are split into
fixed batches (default 1,000), each with its own `SeedSequence.spawn` random stream, so
**every version produces exactly the same `counts.csv`** whatever the number of workers or
the order in which batches finish.

## Versions
| Version | Code | How it runs | Cluster script |
|---|---|---|---|
| Sequential baseline | `src/baseline.py` | all batches one after another in one process | `slurm/baseline.sbatch` |
| Process pool | `src/pool.py` | one batch per task on `--workers` processes; counts are added up | `slurm/strong_pool.sbatch` |
| NumPy vectorization (second approach, inside one core) | `src/vectorized.py` | same batches and seeds as the baseline; the match results and table updates of a whole batch are done with NumPy arrays instead of a Python loop | `slurm/vectorized.sbatch` |
| Slurm job arrays (our additional technique) | `src/array_task.py`, `src/merge_array.py` | each array task simulates its own contiguous block of batches; a merge step adds the counts and checks them against the baseline | `slurm/array_test.sbatch` |

Shared code: `src/data.py` (load CSVs), `src/fixtures.py` (table and remaining fixtures),
`src/strengths.py` (fit strengths), `src/simulate.py` (expected goals, batch seeds, one
batch), `src/table.py` (ranking rules). How a run flows through these files, and what each
timing column means, is in [docs/BASELINE_GUIDE.md](docs/BASELINE_GUIDE.md). Model choice
and backtests: [docs/VALIDATION.md](docs/VALIDATION.md). Ideas beyond the course:
[docs/BEYOND_THE_COURSE.md](docs/BEYOND_THE_COURSE.md).

## Setup
**On the course cluster** (no installation needed). Never run code on the login node: use
the terminal of your JupyterLab session (File → New → Terminal) or a batch job.

```bash
git clone https://github.com/abaurrecoechieu2024-collab/ospc-premier-league-simulation.git
cd ospc-premier-league-simulation
export PATH=/data/software/envs/ospc/bin:$PATH   # course Python 3.12 environment
```

Every script in `slurm/` sets this `PATH` itself. Submit every job **from the repository
root**. The course environment already has everything we use (NumPy, pandas, pytest,
matplotlib, line_profiler); we add no packages.

**On a laptop:** Python 3.12 or newer with `numpy`, `pandas` and `pytest` (plus
`matplotlib` for the notebook and `line_profiler` for `src/profile_lines.py`). The data is
in the repository (`data/raw/`), so no download is needed.

## Quick test (under 5 minutes)
Runs the test suite (53 tests), then 20,000 seasons with the baseline, the pool (4 workers) and the four
job-array tasks, and checks that all three give identical counts. It takes about 10 seconds
of computing.

```bash
sbatch slurm/quick_test.sbatch        # prints the job ID
squeue -u $USER                       # wait until it is no longer listed
cat quick-test-<jobid>.out            # must end with "QUICK TEST PASSED"
```

The same steps by hand, in the JupyterLab terminal (the session has 2 CPUs, so use
`--workers 2`):

```bash
python -m pytest -q
python -m src.baseline --as-of 2026-11-14 --seasons 20000 --output tmp/quick/baseline
python -m src.pool --as-of 2026-11-14 --seasons 20000 --workers 2 --output tmp/quick/pool
for t in 0 1 2 3; do
  python -m src.array_task --as-of 2026-11-14 --seasons 20000 --task-id $t --n-tasks 4 --output tmp/quick/array
done
python -m src.merge_array --folder tmp/quick/array --baseline tmp/quick/baseline/counts.csv
cmp tmp/quick/baseline/counts.csv tmp/quick/pool/counts.csv && echo "pool EQUAL"
```

`tmp/` is ignored by Git. Use a new `--output` folder for every run.

## Running the experiments
**Command-line options** (`src.baseline` and `src.pool`): `--as-of` (snapshot date,
required), `--seasons` (workload, required), `--output` (new folder, required),
`--workers` (pool only, required, at most the Slurm CPUs of the job), `--batch-size`
(default 1000), `--seed` (default 2026), `--repetition` (label written to `timing.csv`),
`--decay` (default 0.5), `--championship` (off by default). `src.array_task` takes
`--as-of`, `--seasons`, `--batch-size`, `--seed`, `--output`, and reads its task number
from Slurm (or `--task-id`/`--n-tasks` by hand).

Each run writes `probabilities.csv`, `counts.csv`, `current_table.csv` and `timing.csv`
(one row: timings, workers, seasons, node, Slurm job ID, date, node load). Pool runs also
write `batch_timings.csv` (one row per batch: worker PID, batch time, completion time).

| Experiment | Command (from the repository root) | Resources, time | Output |
|---|---|---|---|
| Quick test | `sbatch slurm/quick_test.sbatch` | 4 CPUs, under 1 min | `quick-test-<jobid>.out`, `tmp/quick-<jobid>/` |
| Baseline, 5 repetitions | `sbatch slurm/baseline.sbatch` (10,000 seasons) or `SEASONS=200000 sbatch slurm/baseline.sbatch` | 2 CPUs | `baseline-<jobid>.out`, `results/baseline/job-<jobid>/` |
| Baseline, resource use | `sbatch slurm/characterize.sbatch` (1,000,000 seasons, `/usr/bin/time -v`) | 2 CPUs, ~1 min | `results/characterize/` |
| Profile | `sbatch slurm/profile.sbatch` (cProfile + line_profiler) | 2 CPUs | `results/profile/job-<jobid>/` |
| Strong scaling: baseline (1 worker) and pool (2–64 workers), 5 repetitions each, all in one job | `sbatch slurm/strong_pool.sbatch` (10,000,000 seasons; runs the tests first) | **64 CPUs (the whole account limit)**, ~2 h | `results/strong-pool-<jobid>.out`, `results/strong_pool/job-<jobid>/scaling.csv` |
| Direct timing: goal generation vs Python loop (no profiler) | `python -m src.time_goal_generation --as-of 2026-11-14 --seasons 20000` | 1 CPU, a few seconds | printed in the terminal |
| Baseline vs vectorized, 5 repetitions each, same job | `sbatch slurm/vectorized.sbatch` (10,000,000 seasons; `SEASONS=... REPETITIONS=...` to change) | 1 CPU, ~80 min | `results/vectorized-<jobid>.out`, `results/vectorized/job-<jobid>/comparison.csv` |
| Weak scaling: 312,500 seasons per worker, 1–32 workers, 5 repetitions | `sbatch slurm/weak_pool.sbatch` (`SEASONS_PER_WORKER=2000 REPEATS=1` for a quick check) | **64 CPUs**, ~11 min | `results/weak-pool-<jobid>.out`, `results/weak_pool/job-<jobid>/weak.csv`, `weak_summary.csv` | 
| Job array, 4 tasks | `sbatch slurm/array_test.sbatch` (100,000 seasons; `SEASONS=...` to change) | 4 jobs × 2 CPUs | `results/array/array-<jobid>_<task>.out`, `results/array/job-<jobid>/` |
| Counts check: every run vs the baseline of the same size | `python -m src.compare_counts` (searches `results/`) | 1 CPU, a few seconds | `results/counts_check.csv`; exits with an error if any run differs |

| Person D full-size job-array benchmark, 4 tasks × 5 sequential submissions | `sbatch --array=0-3%3 --export=ALL,SEASONS=10000000 slurm/array_test.sbatch` | Up to 3 array tasks at once × 2 logical CPUs, 10M seasons per submission | `results/array/job-<jobid>/`, see [Person D guide](docs/PERSON_D_JOB_ARRAYS.md) |

For Person D's 10M array experiment, including five sequential repetitions, Slurm queue
measurement and reproducible summary analysis, follow
[docs/PERSON_D_JOB_ARRAYS.md](docs/PERSON_D_JOB_ARRAYS.md); the existing
`src/array_summary.py` helper summarizes **actual completed jobs**, not estimated times.


After a job array finishes, merge its counts and compare them with a baseline run **of the
same `--seasons`** (exits with an error if they differ):

```bash
python -m src.baseline --as-of 2026-11-14 --seasons 100000 --output tmp/base-100k   # or reuse results/array/baseline-100k
python -m src.merge_array --folder results/array/job-<jobid> --baseline tmp/base-100k/counts.csv
```

Check a finished job with `sacct -j <jobid> --format=JobID,Elapsed,TotalCPU,AllocCPUS,MaxRSS,State`.

**Cluster limits (per account, shared by the whole group):** 64 CPUs, 4 running jobs and
8 submitted jobs; each array task counts as one job. Slurm counts both hardware threads,
so 64 CPUs = 32 physical cores. Before a scaling job, check `squeue -u $USER`, tell the
group, and stop your JupyterLab session (File → Hub Control Panel → Stop My Server): it
also uses 2 CPUs of the account.

## Results so far
All figures for the slides and the report are drawn by `notebooks/scaling.ipynb` from the
saved result files below and written to `results/plots/`: `fig1_speedup.png`,
`fig2_amdahl.png`, `fig3_breakdown_32.png`, `fig4_weak_scaling.png`, `fig5_vectorized.png`,
`fig6_arrays_vs_pool.png`, and `strong_scaling.png` (earlier 2,000,000-season job 30371).
It only reads CSV files and takes a few seconds. To redraw them, open the notebook from the
`notebooks/` folder in JupyterLab with the OSPC kernel and choose *Run → Run All Cells*, or in
the JupyterLab terminal (not the login node):

```bash
export PATH=/data/software/envs/ospc/bin:$PATH
cd notebooks && jupyter nbconvert --to notebook --execute --inplace scaling.ipynb
```

Strong scaling, 10,000,000 seasons, Slurm job 45004 (node `julia`), median of 5 repetitions.
All 35 runs produced the same `counts.csv`.

| Workers | 1 (baseline) | 2 | 4 | 8 | 16 | 32 | 64 |
|---|---|---|---|---|---|---|---|
| Median time (s) | 697.4 | 351.3 | 175.7 | 88.7 | 46.7 | 27.7 | 21.0 |
| Speedup | 1.0 | 2.0 | 4.0 | 7.9 | 14.9 | 25.2 | 33.2 |
| Efficiency | 100% | 99% | 99% | 98% | 93% | 79% | 52% |

Raw data: `results/strong_pool/job-45004/` (`scaling.csv`, per-batch timings in
`workers-*/repeat-*/output/batch_timings.csv`, summaries in `batch_analysis.csv` and
`batch_summary.csv`; `strong_scaling_summary.csv` gives means, the table above gives medians).
At 32 workers the median run takes 27.7 s instead of the ideal 21.8 s: 5.1 s come from slower
batches (mean batch 85.8 ms vs 70.0 ms at 2 workers), 0.17 s from handing out batches and
waiting at the end, and 0.66 s from the part outside the pool (figure 3). Amdahl's law fitted
on 2–8 workers gives a serial fraction of 0.33% (0.73% if fitted on 2–64 workers, which also
absorbs contention; figure 2). Earlier 2,000,000-season run on 31 physical cores: job 30371
(`results/strong_pool/job-30371/`), kept as an observation.
Job arrays at 100,000 seasons (job 30256) give counts identical to the baseline
(`results/array/job-30256/`). Profiling: `results/profile/job-30261/`.

Weak scaling, 312,500 seasons per worker, Slurm job 44884 (node `fortran`), median of 5 repetitions.
Time outside the parallel part (Python start, loading, writing, pool start-up) stays at about 1.8%.

| Workers (seasons) | 1 (312,500) | 2 | 4 | 8 | 16 | 32 (10,000,000) |
|---|---|---|---|---|---|---|
| Median time (s) | 19.8 | 21.1 | 20.0 | 20.9 | 22.5 | 24.1 |
| Weak efficiency | 100% | 94% | 99% | 95% | 88% | 82% |

Raw data: `results/weak_pool/job-44884/` (`weak.csv`, `weak_summary.csv`), plot `results/plots/weak_scaling.png`.

Job arrays at 10,000,000 seasons, 4 tasks with at most 3 at once (`--array=0-3%3`), 5 submissions
(jobs 45176, 45186, 45198, 45203, 45207, node `fortran`): median 319 s from submission to the last task
(316–321 s); each task ≈ 160 s for 2.5M seasons. All 5 merged results equal the baseline.
For comparison, the pool with 4 workers in one job takes 175.7 s (job 45004, node `julia`):
with `%3` the fourth task waits for a free slot, so the array needs about two task lengths (figure 6).
Raw data: `results/array/job-<jobid>/`, summary `results/array/person_d_summary.csv`.
`python -m src.compare_counts`: 58 runs compared with a baseline of the same size, all identical.

Vectorized vs baseline, 10,000,000 seasons, Slurm job 45119 (node `fortran`), 5 pairs in one job:
baseline 629.9 s, vectorized 315.3 s, so a **2.0× speedup on one core**, with identical counts in all 5 pairs.
Direct timing (no profiler): goal generation is about 23% of the simulation time and the Python loop about 77%.
Raw data: `results/vectorized/job-45119/comparison.csv`; details in `members/david-hyeon/experiments_measurements.md`.

## Repository layout
| Folder | Contents |
|---|---|
| `src/` | simulation code (table of files in [src/README.md](src/README.md)) |
| `tests/` | correctness tests: hand-checked matches and tables, tie-breaks, baseline = pool = arrays |
| `data/` | frozen input CSVs and their provenance ([data/README.md](data/README.md), `snapshot_manifest.json`) |
| `slurm/` | one batch script per experiment |
| `results/` | raw outputs of cluster jobs, by experiment and Slurm job ID, and plots |
| `notebooks/` | analysis and plots from saved results |
| `docs/` | baseline guide, validation, beyond-the-course notes, AI-use record |
| `members/` | each member's log of experiments and measurements |

## Keeping this README correct
The grading rule is that code which does not run from this README scores 0. **Whenever you
change code, commands or results, update this README in the same commit** (the same rule
is in [AGENTS.md](AGENTS.md) and [CLAUDE.md](CLAUDE.md) for AI assistants).

## AI assistance
Parts of the code and documentation were prepared with AI assistants (OpenAI Codex,
ChatGPT, Claude). What each tool did and how it was checked: [docs/AI_USE.md](docs/AI_USE.md).
