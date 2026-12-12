"""Tests for parsing saved Slurm accounting without accessing a cluster."""
import csv

import pytest

from src.array_summary import summarize_job


def make_folder(tmp_path, state="COMPLETED", seasons=(10, 10)):
    folder = tmp_path / "job-555"
    folder.mkdir()
    with (folder / "sacct.psv").open("w") as fh:
        fh.write("JobID|Submit|Start|End|State\n")
        fh.write("555|2026-12-13T12:00:00|2026-12-13T12:00:00|2026-12-13T12:00:13|COMPLETED\n")
        fh.write(f"555_0|2026-12-13T12:00:00|2026-12-13T12:00:02|2026-12-13T12:00:10|{state}\n")
        fh.write("555_1|2026-12-13T12:00:00|2026-12-13T12:00:05|2026-12-13T12:00:13|COMPLETED\n")
    with (folder / "timing_all_tasks.csv").open("w", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=["task_id", "seasons"])
        writer.writeheader()
        writer.writerows([{"task_id": 0, "seasons": seasons[0]},
                          {"task_id": 1, "seasons": seasons[1]}])
    return folder


def test_summary_uses_real_timestamps(tmp_path):
    make_folder(tmp_path)
    row = summarize_job("555", tmp_path, expected_tasks=2, expected_seasons=20)
    assert row["submit_to_last_end_s"] == 13.0
    assert row["median_queue_wait_s"] == 3.5
    assert row["max_queue_wait_s"] == 5.0
    assert row["max_task_elapsed_s"] == 8.0


def test_rejects_failed_tasks(tmp_path):
    make_folder(tmp_path, state="FAILED")
    with pytest.raises(ValueError, match="state"):
        summarize_job("555", tmp_path, expected_tasks=2, expected_seasons=20)


def test_rejects_incorrect_workload(tmp_path):
    make_folder(tmp_path, seasons=(10, 9))
    with pytest.raises(ValueError, match="expected 20 seasons"):
        summarize_job("555", tmp_path, expected_tasks=2, expected_seasons=20)
