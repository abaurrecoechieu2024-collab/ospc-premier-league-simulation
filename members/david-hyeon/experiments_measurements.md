# Experiments and measurements: David Hyeon

See `members/README.md` for the rules and the entry template. Newest entry first.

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