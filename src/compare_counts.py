"""Check that every saved run has exactly the same counts as the baseline of the same size.

Finds every counts.csv (and every merged job-array counts_merged.csv) under a folder,
compares it with a baseline run of the same number of seasons, saves one row per run
to a summary CSV, and exits with an error if any run differs.

Example:
    python -m src.compare_counts --folder results --output results/counts_check.csv
"""
import argparse
from pathlib import Path

import pandas as pd


def describe(path):
    """Version, workers and Slurm job of one run, read from the timing.csv next to it."""
    timing = path.parent / "timing.csv"
    if path.name == "counts_merged.csv":                   # job arrays: one file per task, no timing.csv
        return "array", "", ""
    if not timing.exists():
        return "unknown", "", ""
    row = pd.read_csv(timing).iloc[0]
    return row["version"], row["workers"], row.get("slurm_job_id", "")


def compare_all(folder):
    """One row per run: where it is, what it is, its size, and whether it equals the baseline."""
    files = sorted(folder.rglob("counts.csv")) + sorted(folder.rglob("counts_merged.csv"))
    runs = []
    for path in files:
        counts = pd.read_csv(path, index_col=0)
        version, workers, job = describe(path)
        seasons = int(counts.iloc[0].sum())                 # every team's row adds up to the seasons
        runs.append({"path": path.as_posix(), "version": version, "workers": workers,
                     "slurm_job_id": job, "seasons": seasons, "counts": counts})

    baselines = {}                                          # seasons -> first baseline run of that size
    for run in runs:
        if run["version"] == "baseline" and run["seasons"] not in baselines:
            baselines[run["seasons"]] = run

    for run in runs:
        reference = baselines.get(run["seasons"])
        if reference is None:
            run["baseline"], run["equal"] = "", "no baseline of this size"
        else:
            run["baseline"] = reference["path"]
            run["equal"] = run["counts"].equals(reference["counts"])
    return pd.DataFrame(runs).drop(columns="counts")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--folder", type=Path, default=Path("results"), help="where to look for runs")
    parser.add_argument("--output", type=Path, default=Path("results/counts_check.csv"))
    args = parser.parse_args(argv)

    table = compare_all(args.folder)
    table.to_csv(args.output, index=False)
    checked = table[table["equal"].isin([True, False])]
    different = checked[~checked["equal"].astype(bool)]
    print(f"{len(table)} runs found, {len(checked)} compared with a baseline of the same size")
    print(checked.groupby(["seasons", "version"]).size().to_string())
    print(f"Saved {args.output}")
    if len(different) > 0:
        print("DIFFERENT from the baseline:")
        print(different["path"].to_string(index=False))
        raise SystemExit(1)
    print("ALL EQUAL to the baseline")


if __name__ == "__main__":
    main()