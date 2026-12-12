"""Summarize a weak-scaling job: time, weak efficiency and overhead per worker count.

Weak scaling keeps the work per worker fixed, so ideal = the same time at every
worker count. Weak efficiency = median time with 1 worker / median time with N.
The overhead is everything outside the parallel part (Python start, loading,
fitting, pool start-up and writing), in seconds and as a % of the run.

Example:
    python -m src.weak_summary results/weak_pool/job-<ID>/weak.csv
Writes weak_summary.csv next to the input and results/plots/weak_scaling.png.
"""
import argparse
from pathlib import Path

import pandas as pd

PARTS = ["python_start_seconds", "loading_seconds", "fitting_seconds",
         "pool_startup_seconds", "writing_seconds"]


def summarize(df):
    g = df.groupby("workers")
    out = pd.DataFrame({
        "seasons": g["seasons"].first(),
        "runs": g.size(),
        "elapsed_median": g["elapsed_seconds"].median(),
        "elapsed_min": g["elapsed_seconds"].min(),
        "elapsed_max": g["elapsed_seconds"].max(),
        "simulation_median": g["simulation_seconds"].median(),
        "simulation_min": g["simulation_seconds"].min(),
        "simulation_max": g["simulation_seconds"].max(),
    })
    base = out.loc[out.index.min()]
    out["weak_efficiency_total"] = base["elapsed_median"] / out["elapsed_median"]
    out["weak_efficiency_simulation"] = base["simulation_median"] / out["simulation_median"]
    for part in PARTS:
        out[part.replace("_seconds", "_median")] = g[part].median()
    out["outside_parallel_median"] = g["outside_parallel_seconds"].median()
    out["outside_parallel_percent_median"] = g["outside_parallel_percent"].median()
    out["node_load_median"] = g["node_load_before"].median()
    return out


def plot(summary, path):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib not available: no plot")
        return
    x = summary.index
    fig, (a, b) = plt.subplots(1, 2, figsize=(10, 4))
    for col, label in (("elapsed", "whole run"), ("simulation", "simulation only")):
        med = summary[f"{col}_median"]
        a.errorbar(x, med, yerr=[med - summary[f"{col}_min"], summary[f"{col}_max"] - med],
                   marker="o", capsize=3, label=label)
    a.axhline(summary["simulation_median"].iloc[0], ls="--", c="grey", lw=1, label="ideal (flat)")
    per = int(summary["seasons"].iloc[0] / x[0])
    a.set(xscale="log", xlabel=f"workers ({per:,} seasons each)", ylabel="time (s), median and min–max",
          title="Weak scaling of the pool")
    a.set_xticks(x, [str(w) for w in x])
    a.set_ylim(bottom=0)
    a.legend()
    b.plot(x, summary["outside_parallel_median"], marker="o", label="outside the parallel part")
    b.plot(x, summary["pool_startup_median"], marker="o", label="pool start-up")
    b.set(xscale="log", xlabel="workers", ylabel="seconds (median)", title="Overhead")
    b.set_xticks(x, [str(w) for w in x])
    b.set_ylim(bottom=0)
    b.legend()
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150)
    print(f"Plot: {path}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path, help="weak.csv written by slurm/weak_pool.sbatch")
    parser.add_argument("--plot", type=Path, default=Path("results/plots/weak_scaling.png"))
    args = parser.parse_args(argv)

    summary = summarize(pd.read_csv(args.csv))
    summary.to_csv(args.csv.with_name("weak_summary.csv"))
    cols = ["seasons", "runs", "elapsed_median", "simulation_median", "weak_efficiency_total",
            "weak_efficiency_simulation", "pool_startup_median", "outside_parallel_median",
            "outside_parallel_percent_median"]
    print(summary[cols].round(3).to_string())
    plot(summary, args.plot)


if __name__ == "__main__":
    main()
