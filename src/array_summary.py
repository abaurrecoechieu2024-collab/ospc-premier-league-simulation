"""Summarize measured Slurm job-array runs (never estimates their timings).

For each completed array job, save Slurm accounting in
results/array/job-<JOBID>/sacct.psv, and merge its task outputs first.
See docs/PERSON_D_JOB_ARRAYS.md for reproducible commands.
"""

import argparse
import csv
import re
from datetime import datetime
from pathlib import Path
from statistics import median


def summarize_job(job_id, results_root, expected_tasks=8, expected_seasons=10_000_000):
    folder = Path(results_root) / f"job-{job_id}"
    with (folder / "sacct.psv").open(newline="", encoding="utf-8") as fh:
        accounting = list(csv.DictReader(fh, delimiter="|"))

    tasks = {}
    for row in accounting:
        match = re.fullmatch(rf"{re.escape(str(job_id))}_(\d+)", row.get("JobID", "").strip())
        if not match:
            continue  # Ignore the parent job row and non-task records.
        task_id = int(match.group(1))
        if task_id in tasks:
            raise ValueError(f"{job_id}: duplicate Slurm accounting record for task {task_id}")
        state = row.get("State", "").strip()
        if not state.startswith("COMPLETED"):
            raise ValueError(f"{job_id}: task {task_id} has state {state!r}")
        try:
            submit = datetime.fromisoformat(row["Submit"])
            start = datetime.fromisoformat(row["Start"])
            end = datetime.fromisoformat(row["End"])
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError(f"{job_id}: missing or invalid timestamps for task {task_id}") from exc
        if not submit <= start <= end:
            raise ValueError(f"{job_id}: timestamps out of order for task {task_id}")
        tasks[task_id] = (submit, start, end)

    if set(tasks) != set(range(expected_tasks)):
        raise ValueError(f"{job_id}: expected task IDs 0..{expected_tasks - 1}; found {sorted(tasks)}")

    with (folder / "timing_all_tasks.csv").open(newline="", encoding="utf-8") as fh:
        timings = list(csv.DictReader(fh))
    timing_ids = [int(row["task_id"]) for row in timings]
    if len(timing_ids) != expected_tasks or set(timing_ids) != set(tasks):
        raise ValueError(f"{job_id}: missing or duplicate per-task timing rows")
    seasons = sum(int(row["seasons"]) for row in timings)
    if seasons != expected_seasons:
        raise ValueError(f"{job_id}: expected {expected_seasons:,} seasons, found {seasons:,}")

    wait = [(start - submit).total_seconds() for submit, start, _ in tasks.values()]
    task_elapsed = [(end - start).total_seconds() for _, start, end in tasks.values()]
    makespan = (max(end for _, _, end in tasks.values())
                - min(submit for submit, _, _ in tasks.values())).total_seconds()
    return {
        "job_id": job_id,
        "tasks": expected_tasks,
        "seasons": seasons,
        "submit_to_last_end_s": round(makespan, 3),
        "median_queue_wait_s": round(median(wait), 3),
        "max_queue_wait_s": round(max(wait), 3),
        "max_task_elapsed_s": round(max(task_elapsed), 3),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--job-ids", nargs="+", required=True)
    parser.add_argument("--results-root", type=Path, default=Path("results/array"))
    parser.add_argument("--expected-tasks", type=int, default=8)
    parser.add_argument("--expected-seasons", type=int, default=10_000_000)
    parser.add_argument("--output", type=Path, default=Path("results/array/person_d_summary.csv"))
    args = parser.parse_args(argv)
    rows = [
        summarize_job(job_id, args.results_root, args.expected_tasks, args.expected_seasons)
        for job_id in args.job_ids
    ]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    for row in rows:
        print(f"Job {row['job_id']}: submission-to-completion {row['submit_to_last_end_s']:.1f} s, "
              f"median queue wait {row['median_queue_wait_s']:.1f} s")
    print(f"Median across {len(rows)} repetitions: "
          f"{median(row['submit_to_last_end_s'] for row in rows):.1f} s")
    print(f"Saved {args.output}")


if __name__ == "__main__":
    main()
