# Experiments and measurements: David Hyeon

See `members/README.md` for the rules and the entry template. Newest entry first.

<a id="2026-12-12-numpy-vectorization-full-scale-hpc-benchmark"></a>
## 2026-12-12: NumPy Vectorization — Full-Scale HPC Benchmark

### Objective
Improve simulation performance by replacing Python-loop table construction,
ranking, and finishing-position counting with NumPy vectorized operations while
preserving exact baseline correctness.

### Implementation
- `src/vectorized.py`
- `tests/test_vectorized.py`
- `slurm/vectorized.sbatch`
- `np.add.at()` accumulates fixture-result contributions, including repeated
  appearances by the same team.
- `np.lexsort()` ranks teams; `np.bincount()` accumulates finishing-position
  counts.
- Random-number generation, batch sizes, and random streams were unchanged.

### Correctness validation
- Local vectorization tests: 11 passed.
- Local full test suite: 48 passed, 1 unrelated deprecation warning.
- HPC targeted tests: 20 passed in 0.42 seconds.
- `counts.csv` matched exactly between baseline and vectorized for all five
  full-scale repetitions.

### Experimental configuration
- **Slurm job:** 45119; **node:** `fortran`; **partition:** `cpu`.
- **Git revision:** `1710eb2`.
- **CPUs:** 1 requested per task; 2 reported allocated by Slurm.
- **Memory:** 4 GB requested.
- **Execution:** Each implementation ran as a single process, with numerical
  library thread limits set to 1.
- **Workload:** 10,000,000 seasons per run; batch size 1,000; seed 2026;
  snapshot 2026-11-14; 280 remaining fixtures.
- **Model:** decay 0.5; Championship `False`.
- **Repetitions:** Five baseline/vectorized pairs, run sequentially in the same
  Slurm job.
- **Job duration:** 01:18:54; **final state:** COMPLETED; **exit code:** 0:0.

### Measured simulation results
| Repetition | Baseline (s) | Vectorized (s) | Speedup | Exact counts match |
|---:|---:|---:|---:|:---:|
| 1 | 630.097669 | 314.372114 | 2.004305 | Yes |
| 2 | 632.299177 | 316.609450 | 1.997095 | Yes |
| 3 | 628.576254 | 317.057167 | 1.982533 | Yes |
| 4 | 629.692520 | 313.701793 | 2.007297 | Yes |
| 5 | 628.619604 | 314.571667 | 1.998335 | Yes |
| **Mean** | **629.857045** | **315.262438** | **1.997882** | **Yes (5/5)** |

The speedup is the ratio of the two mean execution times
(629.857045 / 315.262438 = 1.997882x). The mean runtime reduction is
49.946985%, calculated as `1 - mean_vectorized / mean_baseline`.

### Interpretation
The vectorized implementation achieved approximately 2x speedup and reduced
simulation execution time by approximately 50%, without multiprocessing or
changing simulation results. The earlier direct-timing experiment measured goal
generation and random tie-breaking at 24.1% and Python-loop processing at 75.9%
of measured execution time. Goal generation was already vectorized; this
implementation optimizes the subsequent table updates, ranking, and
finishing-position counting.

### Experimental limitations
- Node load varied between runs.
- Baseline always executed before vectorized within each repetition.
- The earlier direct-timing experiment used a smaller workload.
- Cross-implementation equality with other group members' results has not yet
  been independently verified.

### Reproduction and results
```bash
sbatch slurm/vectorized.sbatch
```

Transferred results: [job directory](../../results/vectorized/job-45119/),
[comparison CSV](../../results/vectorized/job-45119/comparison.csv), and
[Slurm output](../../results/vectorized-45119.out).

## 2026-12-12: Direct Timing of Goal Generation and Baseline Processing

Following Matteo's feedback about the discrepancy between cProfile (15%) and
line_profiler (3.6%), I implemented direct timing with `perf_counter()`, without
a profiler. Commit `48a12a5`, branch `person-a-vectorized`.

- **Method:** Timed generation of goals and tie-break values separately from
  baseline Python-loop processing. Percentages use the sum of those two measured
  stages; preparation and batch-seed creation are excluded.
- **Setup:** Snapshot 2026-11-14, batch size 1,000, seed 2026, decay 0.5;
  Championship conversion disabled.
- **Commands:**
  - Local, 20,000 seasons: `python -m src.time_goal_generation --as-of 2026-11-14 --seasons 20000`
  - HPC, 100,000 seasons (directly in JupyterLab terminal on `julia`, in an
    existing two-CPU Slurm allocation): `/data/software/envs/ospc/bin/python -m src.time_goal_generation --as-of 2026-11-14 --seasons 100000`
- **Local run:** 20,000 seasons, 280 remaining matches. Generation: 0.867 s
  (15.7%); Python-loop processing: 4.669 s (84.3%); total measured simulation:
  5.536 s. Tests: 37 passed, 1 warning.
- **HPC run:** Node `julia`; 100,000 seasons, 280 remaining matches. Generation:
  1.719 s (24.1%); Python-loop processing: 5.403 s (75.9%); total measured
  simulation: 7.122 s. Loading: 0.039 s; fitting: 0.006 s. Tests: 36 passed,
  1 failed, 11 warnings. The failure was a process-pool request for four workers
  with only two Slurm CPUs allocated; resource validation correctly rejected it.
  The new timing script's correctness test passed.
- **Conclusion:** This individual HPC run indicates Python-loop processing
  accounts for 75.9% of measured simulation time, motivating the NumPy
  vectorized implementation. These are individual runs, not averages.

### 2026-11-15: Process-pool correctness tests
- **Question:** Does the process pool produce exactly the sequential baseline's counts for the requested worker counts?
- **Setup:** Synthetic four-team inputs, 53 seasons, batch size 10, seed 42; local Windows machine using Python 3.13 (not a cluster measurement).
- **Command:** `python -m pytest -q`
- **Result:** 30 passed, including exact count equality for 1, 2, and 4 workers. One unrelated deprecation warning came from the installed `anyio` pytest plugin.
- **Conclusion:** Local correctness checks passed. Cluster validation and performance measurements are still pending.

### 2026-11-15: Process-pool correctness validation on HPC cluster

- **Question:** Does the process-pool implementation pass the project test suite on the university cluster?
- **Setup:** University HPC cluster (julia), OSPC Python 3.12, branch `person-a-process-pool`.
- **Command:** `/data/software/envs/ospc/bin/python -m pytest -q`
- **Result:** 30 tests passed in 0.50 seconds, including exact baseline-count equality with 1, 2, and 4 workers. Seven DeprecationWarnings related to fork() in a multithreaded process.
- **Conclusion:** Cluster correctness tests passed. Performance and scaling experiments remain pending.