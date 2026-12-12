#!/bin/bash
#SBATCH --job-name=quick-test
#SBATCH --partition=cpu
#SBATCH --cpus-per-task=4
#SBATCH --mem=4G
#SBATCH --time=00:10:00
#SBATCH --output=quick-test-%j.out
# Quick end-to-end check (well under 5 minutes): tests, then 20,000 seasons with the
# baseline, the process pool (4 workers) and the 4 job-array tasks, and a check that
# all three give exactly the same counts.csv.
# Submit from the repository root:  sbatch slurm/quick_test.sbatch
# Then read:                        cat quick-test-<jobid>.out   (ends with "QUICK TEST PASSED")

set -euo pipefail
cd "${SLURM_SUBMIT_DIR:?Submit with sbatch from the repository root}"
export PATH=/data/software/envs/ospc/bin:$PATH   # course Python (cluster guide, section 5)
export OMP_NUM_THREADS=1                          # no hidden library threads
SEASONS="${SEASONS:-20000}"
OUT="tmp/quick-${SLURM_JOB_ID}"                   # tmp/ is git-ignored

echo "Python: $(command -v python)  node: $(hostname)  seasons: ${SEASONS}"
python -m pytest -q

python -m src.baseline --as-of 2026-11-14 --seasons "$SEASONS" --output "$OUT/baseline"
python -m src.pool --as-of 2026-11-14 --seasons "$SEASONS" --workers 4 --output "$OUT/pool"
for TASK in 0 1 2 3; do                           # the 4 array tasks, run one after another
  python -m src.array_task --as-of 2026-11-14 --seasons "$SEASONS" \
    --task-id "$TASK" --n-tasks 4 --output "$OUT/array"
done

python -m src.merge_array --folder "$OUT/array" --baseline "$OUT/baseline/counts.csv"
cmp "$OUT/baseline/counts.csv" "$OUT/pool/counts.csv"
echo "Pool counts EQUAL to the baseline"
cat "$OUT/baseline/probabilities.csv"
echo "QUICK TEST PASSED -> $OUT"
