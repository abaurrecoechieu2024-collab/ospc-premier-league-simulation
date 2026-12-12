#!/bin/bash
#SBATCH --job-name=vectorized
#SBATCH --partition=cpu
#SBATCH --cpus-per-task=1
#SBATCH --mem=4G
#SBATCH --time=03:00:00
#SBATCH --output=results/vectorized-%j.out

# Submit from the repository root with: sbatch slurm/vectorized.sbatch
# Optional overrides: SEASONS=1000000 REPETITIONS=2 sbatch slurm/vectorized.sbatch
set -euo pipefail
cd "${SLURM_SUBMIT_DIR:?Submit with sbatch from the repository root}"

export PATH=/data/software/envs/ospc/bin:$PATH
export OMP_NUM_THREADS=1
export OPENBLAS_NUM_THREADS=1
export MKL_NUM_THREADS=1
export NUMEXPR_NUM_THREADS=1
export PYTHONUNBUFFERED=1

SEASONS="${SEASONS:-10000000}"
BATCH_SIZE=1000
SEED=2026
AS_OF=2026-11-14
REPETITIONS="${REPETITIONS:-5}"
JOB_ID="${SLURM_JOB_ID:?Submit this script with sbatch}"
NODE="${SLURMD_NODENAME:-$(hostname)}"
RESULTS_DIR="results/vectorized/job-${JOB_ID}"
COMPARISON_CSV="${RESULTS_DIR}/comparison.csv"
CODE_REVISION="$(git rev-parse --short HEAD)"

if [[ ! "$SEASONS" =~ ^[1-9][0-9]*$ ]]; then
  echo "SEASONS must be a positive integer; got ${SEASONS}" >&2
  exit 2
fi
if [[ ! "$REPETITIONS" =~ ^[1-9][0-9]*$ ]]; then
  echo "REPETITIONS must be a positive integer; got ${REPETITIONS}" >&2
  exit 2
fi

mkdir -p "$RESULTS_DIR"

echo "Checking vectorized and baseline simulation correctness"
python -m pytest -q tests/test_vectorized.py tests/test_table_and_simulation.py

run_one() {
  local version="$1"
  local module="$2"
  local run_dir="${RESULTS_DIR}/${version}/repeat-${REPETITION}"
  local node_load_before
  local start
  local end

  mkdir -p "$run_dir"
  node_load_before="$(awk '{print $1}' /proc/loadavg)"
  start="$(date +%s.%N)"
  echo "Running ${version}, repetition=${REPETITION}, job=${JOB_ID}, node=${NODE}"

  python -m "$module" \
    --as-of "$AS_OF" \
    --seasons "$SEASONS" \
    --batch-size "$BATCH_SIZE" \
    --seed "$SEED" \
    --repetition "$REPETITION" \
    --output "${run_dir}/output" 2>&1 | tee "${run_dir}/console.log"

  end="$(date +%s.%N)"
  RUN_WALL_SECONDS="$(awk -v a="$start" -v b="$end" 'BEGIN {printf "%.6f", b-a}')"

  python - "${run_dir}/output/timing.csv" "$COMPARISON_CSV" "$version" \
    "$RUN_WALL_SECONDS" "$node_load_before" "$CODE_REVISION" <<'PY'
import csv
import os
import sys

source_path, target_path, version, wall, load_before, revision = sys.argv[1:]
with open(source_path, newline="") as source_file:
    rows = list(csv.DictReader(source_file))
if len(rows) != 1:
    raise ValueError(f"Expected exactly one timing row in {source_path}")
timing = rows[0]
prepare = float(timing["loading_seconds"]) + float(timing["fitting_seconds"])
record = {
    "record_type": "run",
    "version": version,
    "workers": timing["workers"],
    "seasons": timing["seasons"],
    "batch_size": timing["batch_size"],
    "seed": timing["seed"],
    "repetition": timing["repetition"],
    "time": wall,
    "elapsed_seconds": wall,
    "prepare_seconds": f"{prepare:.6f}",
    "compute_seconds": timing["simulation_seconds"],
    "pool_startup_seconds": "0",
    "simulation_seconds": timing["simulation_seconds"],
    "loading_seconds": timing["loading_seconds"],
    "fitting_seconds": timing["fitting_seconds"],
    "writing_seconds": timing["writing_seconds"],
    "node": timing["node"],
    "slurm_job_id": timing["slurm_job_id"],
    "date": timing["date"],
    "node_load": timing["node_load"],
    "node_load_before": load_before,
    "as_of": timing["as_of"],
    "decay": timing["decay"],
    "championship": timing["championship"],
    "code_revision": revision,
    "source_timing_csv": source_path,
    "counts_equal": "",
    "baseline_simulation_seconds": "",
    "vectorized_simulation_seconds": "",
    "baseline_elapsed_seconds": "",
    "vectorized_elapsed_seconds": "",
    "simulation_only_speedup": "",
    "whole_command_speedup": "",
}
fieldnames = list(record)
needs_header = not os.path.exists(target_path) or os.path.getsize(target_path) == 0
with open(target_path, "a", newline="") as target_file:
    writer = csv.DictWriter(target_file, fieldnames=fieldnames)
    if needs_header:
        writer.writeheader()
    writer.writerow(record)
PY
  echo "Appended ${version}, repetition=${REPETITION} timing to ${COMPARISON_CSV}"
}

for ((REPETITION = 1; REPETITION <= REPETITIONS; REPETITION++)); do
  run_one baseline src.baseline
  BASELINE_WALL_SECONDS="$RUN_WALL_SECONDS"

  run_one vectorized src.vectorized
  VECTORIZED_WALL_SECONDS="$RUN_WALL_SECONDS"

  python - \
    "${RESULTS_DIR}/baseline/repeat-${REPETITION}/output/counts.csv" \
    "${RESULTS_DIR}/vectorized/repeat-${REPETITION}/output/counts.csv" \
    "${RESULTS_DIR}/baseline/repeat-${REPETITION}/output/timing.csv" \
    "${RESULTS_DIR}/vectorized/repeat-${REPETITION}/output/timing.csv" \
    "$COMPARISON_CSV" "$BASELINE_WALL_SECONDS" "$VECTORIZED_WALL_SECONDS" \
    "$REPETITION" "$CODE_REVISION" "$JOB_ID" "$NODE" <<'PY'
import csv
import datetime
import os
import sys

import pandas as pd

(
    baseline_counts_path,
    vectorized_counts_path,
    baseline_timing_path,
    vectorized_timing_path,
    comparison_path,
    baseline_wall,
    vectorized_wall,
    repetition,
    revision,
    job_id,
    node,
) = sys.argv[1:]

baseline_counts = pd.read_csv(baseline_counts_path, index_col=0)
vectorized_counts = pd.read_csv(vectorized_counts_path, index_col=0)
if not baseline_counts.index.equals(vectorized_counts.index):
    raise SystemExit("ERROR: baseline and vectorized counts.csv team labels differ")
if not baseline_counts.columns.equals(vectorized_counts.columns):
    raise SystemExit("ERROR: baseline and vectorized counts.csv position labels differ")
if not baseline_counts.equals(vectorized_counts):
    raise SystemExit("ERROR: baseline and vectorized counts.csv values differ")

def read_timing(path):
    with open(path, newline="") as timing_file:
        rows = list(csv.DictReader(timing_file))
    if len(rows) != 1:
        raise ValueError(f"Expected exactly one timing row in {path}")
    return rows[0]

baseline = read_timing(baseline_timing_path)
vectorized = read_timing(vectorized_timing_path)
baseline_simulation = float(baseline["simulation_seconds"])
vectorized_simulation = float(vectorized["simulation_seconds"])
baseline_wall = float(baseline_wall)
vectorized_wall = float(vectorized_wall)
simulation_speedup = baseline_simulation / vectorized_simulation
whole_command_speedup = baseline_wall / vectorized_wall

record = {
    "record_type": "pair",
    "version": "baseline_vs_vectorized",
    "workers": "1",
    "seasons": baseline["seasons"],
    "batch_size": baseline["batch_size"],
    "seed": baseline["seed"],
    "repetition": repetition,
    "time": "",
    "elapsed_seconds": "",
    "prepare_seconds": "",
    "compute_seconds": "",
    "pool_startup_seconds": "0",
    "simulation_seconds": "",
    "loading_seconds": "",
    "fitting_seconds": "",
    "writing_seconds": "",
    "node": node,
    "slurm_job_id": job_id,
    "date": datetime.datetime.now().isoformat(timespec="seconds"),
    "node_load": baseline["node_load"],
    "node_load_before": "",
    "as_of": baseline["as_of"],
    "decay": baseline["decay"],
    "championship": baseline["championship"],
    "code_revision": revision,
    "source_timing_csv": f"{baseline_timing_path};{vectorized_timing_path}",
    "counts_equal": "true",
    "baseline_simulation_seconds": f"{baseline_simulation:.6f}",
    "vectorized_simulation_seconds": f"{vectorized_simulation:.6f}",
    "baseline_elapsed_seconds": f"{baseline_wall:.6f}",
    "vectorized_elapsed_seconds": f"{vectorized_wall:.6f}",
    "simulation_only_speedup": f"{simulation_speedup:.6f}",
    "whole_command_speedup": f"{whole_command_speedup:.6f}",
}
needs_header = not os.path.exists(comparison_path) or os.path.getsize(comparison_path) == 0
with open(comparison_path, "a", newline="") as comparison_file:
    writer = csv.DictWriter(comparison_file, fieldnames=list(record))
    if needs_header:
        writer.writeheader()
    writer.writerow(record)

print(f"Exact counts match for repetition {repetition}.")
print(
    f"Simulation-only speedup (baseline simulation_seconds / vectorized "
    f"simulation_seconds): {simulation_speedup:.3f}x"
)
print(
    f"Whole-command speedup (baseline elapsed_seconds / vectorized "
    f"elapsed_seconds): {whole_command_speedup:.3f}x"
)
PY
done

echo "Completed ${REPETITIONS} baseline/vectorized pairs. Summary CSV: ${COMPARISON_CSV}"
