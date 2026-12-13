"""compare_counts must accept equal runs and catch a run that differs from the baseline."""
import pandas as pd
import pytest

from src.compare_counts import compare_all, main

TEAMS = ["Arsenal", "Chelsea"]


def save_run(folder, version, workers, counts):
    """Write a counts.csv and a timing.csv the way our scripts do (2 teams, 2 positions)."""
    folder.mkdir(parents=True)
    pd.DataFrame(counts, index=TEAMS, columns=["1", "2"]).to_csv(folder / "counts.csv")
    pd.DataFrame([{"version": version, "workers": workers, "slurm_job_id": 1}]).to_csv(
        folder / "timing.csv", index=False)


def test_equal_runs_pass(tmp_path):
    save_run(tmp_path / "baseline", "baseline", 1, [[7, 3], [3, 7]])     # 10 seasons
    save_run(tmp_path / "pool-4", "pool", 4, [[7, 3], [3, 7]])
    save_run(tmp_path / "other-size", "pool", 2, [[15, 5], [5, 15]])     # 20 seasons: no baseline
    table = compare_all(tmp_path).set_index("version")
    assert table.loc["pool"].query("seasons == 10")["equal"].item() is True
    assert table.loc["pool"].query("seasons == 20")["equal"].item() == "no baseline of this size"
    main(["--folder", str(tmp_path), "--output", str(tmp_path / "check.csv")])   # no error


def test_different_run_fails(tmp_path):
    save_run(tmp_path / "baseline", "baseline", 1, [[7, 3], [3, 7]])
    save_run(tmp_path / "pool-4", "pool", 4, [[6, 4], [4, 6]])          # same size, other counts
    with pytest.raises(SystemExit):
        main(["--folder", str(tmp_path), "--output", str(tmp_path / "check.csv")])
    check = pd.read_csv(tmp_path / "check.csv")
    assert list(check["equal"]) == [True, False]                        # baseline, pool-4