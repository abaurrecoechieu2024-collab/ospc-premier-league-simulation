### 2026-12-12: Full-size strong scaling (Person C)

- **Question:** How does the process pool scale at 10 million seasons, and why does efficiency decrease at higher worker counts?
- **Setup:** Snapshot 2026-11-14, seed 2026, batch size 1000, 10 million seasons per run. Sequential baseline and 2, 4, 8, 16, 32 and 64 workers, five repetitions each. Slurm job 45004, node julia, 64 CPUs, 16 GB RAM. Code revision 6a8439e.
- **Command:** `sbatch --export=ALL,SEASONS=10000000 slurm/strong_pool.sbatch`
- **Result:** All 35 runs completed in 2h 00m 15s. All 36 tests passed and all 35 counts files matched the baseline exactly.

| Workers | Mean runtime (s) | Speedup | Efficiency |
|---:|---:|---:|---:|
| 1 | 697.50 | 1.00 | 100.00% |
| 2 | 352.82 | 1.98 | 98.85% |
| 4 | 176.23 | 3.96 | 98.95% |
| 8 | 88.64 | 7.87 | 98.36% |
| 16 | 47.14 | 14.80 | 92.48% |
| 32 | 28.11 | 24.81 | 77.53% |
| 64 | 21.42 | 32.57 | 50.89% |

- **Conclusion:** Scaling is nearly ideal up to 8 workers. Mean batch duration increases from 70.3 ms at 2 workers to 86.9 ms at 32 and 128.5 ms at 64. Pool startup remains small (0.083 s at 64 workers). The estimated mean tail gap increases from 20.5 ms to 62.9 ms. Batch slowdown is the main observed contributor, consistent with shared hardware resource contention. The exact hardware causes were not measured directly.
- **Raw results:** [Scaling CSV](../../results/strong_pool/job-45004/scaling.csv)
- **Summary:** [Strong scaling summary](../../results/strong_pool/job-45004/strong_scaling_summary.csv)
- **Batch measurements:** [Batch summary](../../results/strong_pool/job-45004/batch_summary.csv)

# Experiments and measurements: Armando Hernandez

See `members/README.md` for the rules and the entry template. Newest entry first.
### 2026-11-16: Task D - Process-pool scaling test

- **Question:** Does increasing the number of workers improve simulation performance while keeping the results correct?
- **Setup:** 100,000 Premier League seasons, snapshot 2026-11-14, batch size 1,000, seed 2026. Preliminary interactive test on haskell, with a Slurm allocation limited to 2 CPUs.
- **Command:** `OMP_NUM_THREADS=1 python -m src.pool --as-of 2026-11-14 --seasons 100000 --batch-size 1000 --seed 2026 --workers "$w" --output "results/scaling-pool-${w}w"` (tested with w = 1, 2, 4).
- **Result:** The 1-worker run took 7.42 seconds and the 2-worker run took 5.09 seconds. Preliminary speedup was 1.46x, with 72.9% efficiency. The 4-worker attempt failed because SLURM_CPUS_PER_TASK was 2. Raw timings are saved in `results/exploratory/scaling-pool-1w/timing.csv` and `results/exploratory/scaling-pool-2w/timing.csv`.
- **Conclusion:** Two workers improved performance, giving a preliminary speedup of 1.46x. However, the JupyterLab session had 2 logical CPUs sharing 1 physical core, so both workers competed for the same physical core. This helps explain why the speedup was below the ideal 2x. These interactive measurements are exploratory and should not be used as official cluster benchmarks.

### 2026-11-16: Task D - Correctness verification

- **Question:** Do the sequential and parallel versions produce identical simulation results?
- **Setup:** 100,000 seasons, snapshot 2026-11-14, batch size 1,000, seed 2026. Preliminary interactive checks.
- **Command:** `python -m src.merge_array --folder results/array-100k-test --baseline results/baseline-100k-test/counts.csv`. Process-pool results were also compared against the baseline using pandas `DataFrame.equals()`. (The counts files used here were local and are not committed; only `results/exploratory/baseline-100k-test/timing.csv` is in the repo.)
- **Result:** The four array tasks merged successfully and produced counts equal to the sequential baseline. Both the 1-worker and 2-worker process-pool results also matched the baseline exactly.
- **Conclusion:** The tested parallel implementations preserved correctness for this workload. Full cluster scaling and automated tests are still required.
### 2026-11-15: Baseline simulation test

- **Question:** How long does it take to simulate 1 million Premier League seasons?
- **Setup:** I checked the results of an existing cluster job (Job 29781, run by Theo) that simulated 1 million seasons using 2 CPUs and 2 GB of memory. I used the data from 2026-11-14 and set OMP_NUM_THREADS=1.
- **Command:** `sbatch slurm/characterize.sbatch` (runs `python -m src.baseline --as-of 2026-11-14 --seasons 1000000 --output results/characterize/job-29781`).
- **Result:** The simulation took 61.23 seconds. The full job took 62 seconds. CPU usage was around 99%, and memory usage was around 114 MB. Everything ran successfully. The results are saved in `results/characterize/characterize-29781.out` and `results/characterize/sacct-29781.txt`.
- **Conclusion:** These results show how fast the original simulation runs. We can use these results later to compare it with the parallel version.
