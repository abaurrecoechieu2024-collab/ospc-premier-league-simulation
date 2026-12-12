#!/bin/bash
#SBATCH --job-name=weak-pool
#SBATCH --partition=cpu
#SBATCH --cpus-per-task=64
#SBATCH --mem=16G
#SBATCH --time=01:30:00
#SBATCH --output=results/weak-pool-%j.out

# Person B: weak scaling of the process pool + one overhead measured directly.
# The work per worker is fixed (312,500 seasons), so 1 worker = 312,500 seasons
# and 32 workers = 10,000,000 seasons. Ideal weak scaling = the same time at every size.
#
# Submit from the repository root, then stop JupyterLab so the job gets all 64 CPUs:
#   sbatch slurm/weak_pool.sbatch
# Quick test (a few seconds per run):
#   SEASONS_PER_WORKER=2000 REPEATS=1 sbatch slurm/weak_pool.sbatch
# Summary afterwards:
#   python -m src.weak_summary results/weak_pool/job-<ID>/weak.csv
set -euo pipefail
cd "${SLURM_SUBMIT_DIR:?Submit with sbatch from the repository root}"
export PATH=/data/software/envs/ospc/bin:$PATH
export OMP_NUM_THREADS=1
export PYTHONUNBUFFERED=1

SEASONS_PER_WORKER="${SEASONS_PER_WORKER:-312500}"
WORKER_LIST="${WORKER_LIST:-1 2 4 8 16 32}"
REPEATS="${REPEATS:-5}"
BATCH_SIZE=1000
SEED=2026
AS_OF=2026-11-14
JOB_ID="${SLURM_JOB_ID:?Submit this script with sbatch}"
RESULTS_DIR="results/weak_pool/job-${JOB_ID}"
CSV="${RESULTS_DIR}/weak.csv"
CODE_REVISION="$(git rev-parse --short HEAD 2>/dev/null || echo unknown)"
mkdir -p "$RESULTS_DIR"

echo "job=${JOB_ID} node=${SLURMD_NODENAME:-$(hostname)} cpus=${SLURM_CPUS_PER_TASK:-?} nproc=$(nproc)"
echo "seasons per worker=${SEASONS_PER_WORKER} workers=[${WORKER_LIST}] repeats=${REPEATS} revision=${CODE_REVISION}"

# Never measure incorrect code.
python -m pytest -q

# Repetitions are the outer loop, so a busy period on the node hits every
# worker count a little instead of one worker count a lot.
for REPETITION in $(seq 1 "$REPEATS"); do
  for WORKERS in $WORKER_LIST; do
    SEASONS=$((SEASONS_PER_WORKER * WORKERS))
    RUN_DIR="${RESULTS_DIR}/workers-${WORKERS}/repeat-${REPETITION}"
    mkdir -p "$RUN_DIR"
    LOAD_BEFORE="$(awk '{print $1}' /proc/loadavg)"
    echo "Running workers=${WORKERS}, seasons=${SEASONS}, repetition=${REPETITION}"

    # Wall time of the whole command: Python start + imports + loading + fitting
    # + pool start-up + simulation + writing. Everything except the simulation
    # is outside the parallel part.
    START="$(date +%s.%N)"
    python -m src.pool \
      --as-of "$AS_OF" \
      --seasons "$SEASONS" \
      --batch-size "$BATCH_SIZE" \
      --seed "$SEED" \
      --repetition "$REPETITION" \
      --workers "$WORKERS" \
      --output "${RUN_DIR}/output" > "${RUN_DIR}/console.log" 2>&1
    END="$(date +%s.%N)"
    LOAD_AFTER="$(awk '{print $1}' /proc/loadavg)"

    python - "${RUN_DIR}/output/timing.csv" "$CSV" "$START" "$END" \
      "$LOAD_BEFORE" "$LOAD_AFTER" "$SEASONS_PER_WORKER" "$CODE_REVISION" <<'PY'
import csv
import os
import sys

source, target, start, end, load_before, load_after, per_worker, revision = sys.argv[1:]
with open(source, newline="") as f:
    (r,) = list(csv.DictReader(f))
wall = float(end) - float(start)
inside = {k: float(r[k]) for k in ("loading_seconds", "fitting_seconds",
                                   "pool_startup_seconds", "simulation_seconds",
                                   "writing_seconds")}
# Python start-up, imports and exit: the part of the wall time not timed inside Python.
python_start = wall - sum(inside.values())
outside = wall - inside["simulation_seconds"]
record = {
    "version": "pool", "workers": r["workers"], "seasons": r["seasons"],
    "seasons_per_worker": per_worker, "batch_size": r["batch_size"], "seed": r["seed"],
    "repetition": r["repetition"],
    "elapsed_seconds": f"{wall:.6f}",
    "simulation_seconds": r["simulation_seconds"],
    "pool_startup_seconds": r["pool_startup_seconds"],
    "loading_seconds": r["loading_seconds"],
    "fitting_seconds": r["fitting_seconds"],
    "writing_seconds": r["writing_seconds"],
    "python_start_seconds": f"{python_start:.6f}",
    "outside_parallel_seconds": f"{outside:.6f}",
    "outside_parallel_percent": f"{100 * outside / wall:.3f}",
    "node": r["node"], "slurm_job_id": r["slurm_job_id"], "date": r["date"],
    "node_load": r["node_load"], "node_load_before": load_before, "node_load_after": load_after,
    "as_of": r["as_of"], "code_revision": revision,
}
new = not os.path.exists(target) or os.path.getsize(target) == 0
with open(target, "a", newline="") as f:
    w = csv.DictWriter(f, fieldnames=record.keys())
    if new:
        w.writeheader()
    w.writerow(record)
print(f"  wall {wall:.2f} s, simulation {float(r['simulation_seconds']):.2f} s, "
      f"outside the parallel part {outside:.2f} s ({100 * outside / wall:.1f}%)")
PY
  done
done

python -m src.weak_summary "$CSV"
sacct -j "$JOB_ID" --format=JobID,Elapsed,TotalCPU,MaxRSS,NodeList,AllocCPUS > "${RESULTS_DIR}/sacct-${JOB_ID}.txt" || true
echo "Done. Raw rows: ${CSV}"
