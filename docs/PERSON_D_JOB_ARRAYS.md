# Person D — full-size Slurm job-array experiment

**Status: completed; five full-size runs verified, median 319 seconds.** This guide uses the
existing, previously tested `slurm/array_test.sbatch` and `src/array_task.py`, rather
than introducing a duplicate Slurm script.

## Question and setup

Can Slurm job arrays independently simulate **10,000,000 Premier League seasons**
and reproduce the sequential result? How long does the full array take including
queue waiting, and how does that compare with the Python process pool?

- Frozen snapshot: `2026-11-14`; seed: `2026`; batch size: `1000`.
- **4 tasks**, each processing 2,500,000 seasons (2,500 batches).
- `--array=0-3%3`: tasks 0–3, at most **three simultaneously**.
- Each task requests 2 logical CPUs and 2 GiB RAM from the existing batch script.
  The Python task itself is not multithreaded; the extra logical CPU reflects the
  existing project configuration, not an assertion of two-core speedup.
- Perform **five** separate Slurm submissions (five repetitions), not five arrays
  simultaneously: the account allows only eight submitted tasks and four running
  jobs. Coordinate with teammates using the shared cluster allocation.

## Step 1 — Submit one repetition on the cluster

In the *JupyterLab terminal*, from the repository root (the folder containing
`src/`, `slurm/` and `README.md`):

```bash
git pull --rebase
export PATH=/data/software/envs/ospc/bin:$PATH
squeue -u "$USER"
mkdir -p results/array
sbatch --array=0-3%3 --export=ALL,SEASONS=10000000 slurm/array_test.sbatch
```

Write down the actual job ID printed by `sbatch`, then coordinate with your team:
the JupyterLab session uses resources too. If quotas block submission, **do not
resubmit repeatedly**; confirm the group's current jobs first.

## Step 2 — Check completion and correctness

Replace `12345` with the job ID returned by Slurm; these commands must be run
**only after all four array tasks have completed**:

```bash
JOB=12345
squeue -j "$JOB"
sacct -j "$JOB" -X --format=JobID,State,Elapsed,AllocCPUS,NodeList
python -m src.merge_array --folder "results/array/job-$JOB" \
  --baseline results/strong_pool/job-45004/workers-1/repeat-1/output/counts.csv
```

Expected: **`4 tasks merged`**, **`seasons per team: 10,000,000`** and
**`EQUAL to the baseline`**. This baseline path is the group's committed,
10-million-season sequential run from job 45004, which used the same date,
batch size and seed. If task count, seasons or equality differs, investigate
before reporting success. Each repetition has a unique job ID/output folder.

## Step 3 — Record real queue and completion time

Save `sacct` output **with headers** in the run's results folder:

```bash
sacct -j "$JOB" -X -P --format=JobID,Submit,Start,End,State \
  > "results/array/job-$JOB/sacct.psv"
```

The `src.array_summary` helper reads that file plus the merged
`timing_all_tasks.csv`, validates the completed task IDs and workload, then
computes: (1) submission-to-last-task-completion, (2) median and maximum
per-task queue wait, (3) maximum individual task duration. Unlike
`simulation_seconds`, the first metric includes scheduling and waiting
between the two scheduling waves (three tasks, then one).

Repeat Steps 1–3 **sequentially until you have five completed job IDs**.
Then run, replacing each placeholder with a real ID:

```bash
python -m src.array_summary --job-ids ID1 ID2 ID3 ID4 ID5
cat results/array/person_d_summary.csv
```

The summary reports the median of those five submissions. **Never invent or
backfill missing numbers.** Keep the raw `sacct.psv`, per-task timings, merged
counts, and summary CSV under `results/array/` for reproducibility.

## Step 4 — Interpret and contribute to the report

Process-pool reference: job 45004, 10M seasons, median of five repetitions:
4 workers **175.69 s**, 8 workers **88.68 s**, 64 workers **21.03 s**.
Sources: `results/strong_pool/job-45004/scaling.csv`.

The array uses a **maximum of three Slurm tasks concurrently**, and task
allocations/waiting differ from the pool benchmarks. Compare measurements
carefully rather than claiming an equal-resource speedup from raw times alone.

**Report prompts:**
1. Explain that one Slurm array contains separately scheduled tasks. Each
   task reads its `SLURM_ARRAY_TASK_ID` and processes a disjoint, deterministic
   set of batches. Their counts are summed and checked against the baseline.
2. Report **measured** median submission-to-completion time and queue wait
   over five repetitions. Show all five Slurm IDs and source files.
3. Discuss overhead: queue waiting, two scheduling waves, Python startup,
   independent data/model loading, and merging; these are possible causes,
   not measured CPU bottlenecks unless separately profiled.
4. Explain when arrays are useful: independent parameter sweeps or batch jobs;
   contrast with one coordinated Python pool inside a Slurm allocation.

**150-word report contribution - measured results:**

> We evaluated Slurm job arrays for the Premier League Monte Carlo simulation. Each run launched four independently scheduled tasks (`--array=0-3%3`), allowing at most three concurrent tasks. Each task processed 2,500 disjoint batches; together they simulated 10,000,000 seasons per team.
>
> We merged task outputs and confirmed exact equality with the sequential baseline in all five runs (jobs 45176, 45186, 45198, 45203, and 45207). Submission-to-completion times were 319, 316, 319, 321, and 320 seconds, giving a **median of 319 seconds**.
>
> Median task queue wait was 0 seconds, although the fourth task had to wait for an available slot. The first run's maximum queue wait was 159 seconds. This two-wave scheduling increased completion time.
>
> The four-worker process-pool reference took 175.69 seconds, but differing resource allocations prevent a controlled speedup comparison. Job arrays are useful for independent workloads, although scheduling, startup, and merging overhead affect end-to-end performance.

## Step 5 — Share actual results

After checking the outputs, add **only your new experiment files**, your
newest-first individual experiment-log entry in `members/`, and any final
report changes on a separate Git branch / pull request. Never overwrite
a teammate's result files. Update the root `README.md` together with any
change to code, run commands, or measured results.

### AI disclosure

This guide and the `src/array_summary.py` helper were drafted with ChatGPT
(OpenAI), requested by Isabella. The simulation and initial array script were
already in the repository. No 10M array experiment was executed by ChatGPT.
Review the commands and generated code against your syllabus before use;
log actual Slurm job IDs, verification, and any further AI assistance.
