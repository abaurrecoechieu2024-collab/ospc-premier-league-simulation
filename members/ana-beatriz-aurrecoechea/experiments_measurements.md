# Experiments and measurements: Ana Beatriz Aurrecoechea

### 2026-12-13: Final figures from the 10M runs
- **Question:** what do the final full-size measurements show, in one figure per experiment, with the same method everywhere?
- **Setup:** saved results only (no new simulation): strong scaling job 45004 (`julia`), weak scaling job 44884, vectorized job 45119 and job arrays 45176, 45186, 45198, 45203, 45207 (all `fortran`), 10,000,000 seasons, 5 repetitions each. Speedup = baseline ÷ version, medians.
- **Command:** `cd notebooks && jupyter nbconvert --to notebook --execute --inplace scaling.ipynb` (or Run All Cells in JupyterLab)
- **Result:** `results/plots/fig1`–`fig6` and `strong_scaling.png`.

| Experiment | Median result |
|---|---|
| Pool, 32 / 64 workers (job 45004) | 27.7 s / 21.0 s vs baseline 697.4 s: speedup 25.2× / 33.2×, efficiency 79% / 52% |
| Amdahl serial fraction | 0.33% (fit 2–8 workers), 0.73% (fit 2–64) |
| 32 workers, where the 27.7 s go | ideal 21.8 s + slower batches 5.1 s + waiting 0.17 s + outside the pool 0.66 s |
| Weak scaling, 32 workers (job 44884) | 24.1 s vs 19.8 s with 1 worker: efficiency 0.82; outside the parallel part 1.9% |
| Vectorized, 1 core (job 45119) | 315 s vs baseline 630 s: 2.0× |
| Job arrays, 4 tasks, `%3` | one task 158 s; submit → last task 319 s; pool with 4 workers 175.7 s |

- **Conclusion:** the drop at 32 and 64 workers comes mostly from batches getting slower when many workers share the node (85.8 ms vs 70.0 ms per batch), not from serial code or start-up. The README table had means labelled "median"; I corrected it to medians so the README, the figures and the slides quote the same numbers. Pool and arrays ran on different nodes (`fortran` is ~10% faster per core), so figure 6 gives speedups only for same-node bars.

### 2026-12-12/13: README rewrite, quick test and agent rules
- **Question:** can someone who has never seen the project run it from the README alone, and check it in under 5 minutes? (Professor's feedback, 11 Dec.)
- **Setup:** `main` after the 12 Dec merges; course cluster, `export PATH=/data/software/envs/ospc/bin:$PATH`.
- **What I did:** rewrote the root `README.md` from the code and the `slurm/` scripts (what the project does, versions, setup, experiments with their commands, results); added `slurm/quick_test.sbatch` (tests, then 20,000 seasons with the baseline, the pool with 4 workers and the 4 job-array tasks, and a check that all counts are identical); added `AGENTS.md` and `CLAUDE.md` with the instructor's rule *"whenever you change code, commands or results, update README.md"*.
- **Command:** `sbatch slurm/quick_test.sbatch`, then `cat quick-test-<jobid>.out`
- **Result:** Slurm job 45135 ended with `QUICK TEST PASSED`: tests passed, and baseline, pool and job-array counts were identical.
- **Conclusion:** the README commands work on the cluster; any later change to code, commands or results must update the README in the same commit.

### 15 nov 2026 #1: Running the same simulation twice

**What I tested:** Would the program give the same results if I ran it twice with the same settings?

**Setup:** My laptop, results through 14 November 2026, 1,000 simulated seasons, batch size 1,000, and seed 2026.

| Step | Command | Result |
|---|---|---|
| First run | `python -m src.baseline --as-of 2026-11-14 --seasons 1000 --batch-size 1000 --seed 2026 --output results/ana-manual-repeat-1` | Completed 1,000 simulations. |
| Second run | `python -m src.baseline --as-of 2026-11-14 --seasons 1000 --batch-size 1000 --seed 2026 --output results/ana-manual-repeat-2` | Completed another 1,000 simulations with the same settings. |
| Compare results | `diff -s results/ana-manual-repeat-1/counts.csv results/ana-manual-repeat-2/counts.csv` | The files were identical. |

**Conclusion:** The program gave exactly the same results both times. This means we can repeat this experiment reliably. It does **not** prove that the football predictions are accurate—only that the same settings produce the same answer.

### 15 nov 2026 #2: Increasing the number of simulations

**Question:** How do more simulations affect the predictions and running time?

**Setup:** My laptop; snapshot 14 November 2026; batch size 1,000; seed 2026; same model and one worker.

| Run | Command |
|---|---|
| 1,000 seasons | `python -m src.baseline --as-of 2026-11-14 --seasons 1000 --batch-size 1000 --seed 2026 --output results/ana-manual-repeat-1` |
| 10,000 seasons | `python -m src.baseline --as-of 2026-11-14 --seasons 10000 --batch-size 1000 --seed 2026 --output results/ana-manual-10000` |
| 100,000 seasons | `python -m src.baseline --as-of 2026-11-14 --seasons 100000 --batch-size 1000 --seed 2026 --output results/ana-manual-100000` |

**Prediction results:** I compared the saved probability files using pandas.

| Team | Title chance: 1,000 seasons | Title chance: 10,000 seasons | Change |
|---|---:|---:|---:|
| Arsenal | 77.70% | 78.47% | +0.77 percentage points |
| Man City | 15.60% | 13.99% | −1.61 percentage points |
| Liverpool | 1.30% | 1.93% | +0.63 percentage points |

Arsenal remained the favourite. The largest change across all teams was 1.61 percentage points.

**Running time and calculated guesses:**

| Simulated seasons | Simulation time | Status |
|---|---:|---|
| 1,000 | 0.05 seconds | Measured |
| 10,000 | 0.45 seconds | Measured |
| 100,000 | 4.53 seconds (estimated 4.50) | Measured |
| 1,000,000 | About 45 seconds | Calculated guess |
| 10,000,000 | About 7.5 minutes | Calculated guess |

**Assumption:** Using the same laptop, model, batch size, and one worker, simulation time will grow roughly in proportion to the number of seasons. These guesses use the measured 10,000-season run as a starting point and exclude loading and fitting.

**Conclusion:** Running **10 times more simulations took about 9 times longer**. From 10,000 to 100,000 seasons, simulation time grew from 0.45 to 4.53 seconds, close to the 4.50-second estimate. Loading the data and estimating team strengths stayed almost unchanged because they happen once per run. Small timing differences can come from rounding and other laptop activity.

More simulations slightly changed the probabilities and can reduce random fluctuation, but they do not prove prediction accuracy. The 1,000,000 and 10,000,000-season workloads have not been tested yet, and these single laptop runs are not cluster performance measurements.
