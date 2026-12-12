"""Compare random goal generation time with baseline Python-loop processing.

Example:
    python -m src.time_goal_generation --as-of 2026-11-14 --seasons 20000
"""
import argparse
from time import perf_counter

import pandas as pd

from .baseline import add_counts, prepare
from .simulate import batch_seeds, generate_batch
from .table import rank_teams, update_table


def process_batch(goals, tiebreak, inputs):
    """Process generated seasons using the baseline's Python loops."""
    table0, fixtures = inputs["table"], inputs["fixtures"]
    n_teams = len(table0)
    counts = [[0] * n_teams for _ in range(n_teams)]
    for season in range(len(goals)):
        table = [row.copy() for row in table0]
        for (home, away), (hg, ag) in zip(fixtures, goals[season].tolist()):
            update_table(table, home, away, hg, ag)
        for position, team in enumerate(rank_teams(table, tiebreak[season].tolist())):
            counts[team][position] += 1
    return counts


def time_simulation(inputs, n_seasons, batch_size, seed):
    """Return cumulative generation and Python-loop processing times."""
    n_teams = len(inputs["teams"])
    total = [[0] * n_teams for _ in range(n_teams)]
    generation_seconds = 0.0
    processing_seconds = 0.0

    for n, seed_seq in batch_seeds(n_seasons, batch_size, seed):
        start = perf_counter()
        goals, tiebreak = generate_batch(seed_seq, n, inputs["rates"], n_teams)
        generation_seconds += perf_counter() - start

        start = perf_counter()
        add_counts(total, process_batch(goals, tiebreak, inputs))
        processing_seconds += perf_counter() - start

    return generation_seconds, processing_seconds


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", default="data/raw")
    parser.add_argument("--as-of", required=True, help="snapshot date, e.g. 2026-11-14")
    parser.add_argument("--seasons", type=int, default=20000)
    parser.add_argument("--batch-size", type=int, default=1000)
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--decay", type=float, default=0.5)
    parser.add_argument("--championship", action="store_true",
                        help="also use Championship games for promoted teams")
    args = parser.parse_args(argv)

    inputs, _, loading_seconds, fitting_seconds = prepare(
        args.data_dir,
        pd.Timestamp(args.as_of),
        args.decay,
        championship=args.championship,
    )
    generation_seconds, processing_seconds = time_simulation(
        inputs, args.seasons, args.batch_size, args.seed
    )
    total_simulation_seconds = generation_seconds + processing_seconds
    generation_percent = generation_seconds / total_simulation_seconds * 100
    processing_percent = processing_seconds / total_simulation_seconds * 100
    print(
        f"{args.seasons:,} seasons across {len(inputs['fixtures'])} remaining matches: "
        f"generation (goals + tie-breaks) {generation_seconds:.3f} s "
        f"({generation_percent:.1f}%; {generation_seconds / args.seasons:.6f} s/season); "
        f"Python-loop processing {processing_seconds:.3f} s "
        f"({processing_percent:.1f}%; {processing_seconds / args.seasons:.6f} s/season). "
        f"Total measured simulation time {total_simulation_seconds:.3f} s. "
        f"Preparation: loading {loading_seconds:.3f} s, fitting {fitting_seconds:.3f} s."
    )


if __name__ == "__main__":
    main()
