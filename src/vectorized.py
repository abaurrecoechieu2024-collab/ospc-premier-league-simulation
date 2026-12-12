"""NumPy-vectorized simulation of batches of Premier League seasons.

Example:
    python -m src.vectorized --as-of 2026-11-14 --seasons 1000 \\
        --output results/vectorized-run
"""
import os
from time import perf_counter

import numpy as np
import pandas as pd

from .baseline import parse_args, prepare, write_results
from .simulate import batch_seeds, generate_batch


def _apply_fixtures(standings, fixtures, goals):
    """Accumulate all fixture results into season-by-team standings arrays."""
    n_seasons = standings.shape[0]
    fixture_indices = np.asarray(fixtures, dtype=np.intp).reshape(-1, 2)
    if fixture_indices.size == 0:
        return standings

    home_teams = fixture_indices[:, 0]
    away_teams = fixture_indices[:, 1]
    home_goals = goals[:, :, 0].astype(np.int64, copy=False)
    away_goals = goals[:, :, 1].astype(np.int64, copy=False)

    home_points = np.where(
        home_goals > away_goals, 3, np.where(home_goals == away_goals, 1, 0)
    )
    away_points = np.where(
        away_goals > home_goals, 3, np.where(home_goals == away_goals, 1, 0)
    )
    season_indices = np.arange(n_seasons)[:, None]

    np.add.at(standings[:, :, 0], (season_indices, home_teams[None, :]), home_points)
    np.add.at(standings[:, :, 0], (season_indices, away_teams[None, :]), away_points)
    np.add.at(standings[:, :, 1], (season_indices, home_teams[None, :]), home_goals)
    np.add.at(standings[:, :, 1], (season_indices, away_teams[None, :]), away_goals)
    np.add.at(standings[:, :, 2], (season_indices, home_teams[None, :]), away_goals)
    np.add.at(standings[:, :, 2], (season_indices, away_teams[None, :]), home_goals)
    return standings


def _rank_seasons(standings, tiebreak):
    """Return teams in baseline order for every season."""
    n_seasons, n_teams = standings.shape[:2]
    goal_difference = standings[:, :, 1] - standings[:, :, 2]
    team_indices = np.broadcast_to(
        np.arange(n_teams, dtype=np.intp), (n_seasons, n_teams)
    )
    return np.lexsort(
        (
            team_indices,
            -tiebreak,
            -standings[:, :, 1],
            -goal_difference,
            -standings[:, :, 0],
        ),
        axis=1,
    )


def _count_finishing_positions(ranked_teams, n_teams):
    """Return counts[team][position] for the ranked seasons."""
    positions = np.broadcast_to(
        np.arange(n_teams, dtype=np.intp), ranked_teams.shape
    )
    flat_indices = (ranked_teams * n_teams + positions).ravel()
    return np.bincount(flat_indices, minlength=n_teams * n_teams).reshape(
        n_teams, n_teams
    )


def _process_generated_batch(goals, tiebreak, inputs):
    """Process generated outcomes without Python loops over seasons or teams."""
    n_seasons = goals.shape[0]
    n_teams = len(inputs["teams"])
    current_table = np.asarray(inputs["table"], dtype=np.int64)
    standings = np.broadcast_to(
        current_table, (n_seasons, n_teams, current_table.shape[1])
    ).copy()
    _apply_fixtures(standings, inputs["fixtures"], goals)
    ranked_teams = _rank_seasons(standings, tiebreak)
    return _count_finishing_positions(ranked_teams, n_teams)


def simulate_vectorized_batch(seed_seq, n, inputs):
    """Simulate one fixed-size random batch and return position counts."""
    goals, tiebreak = generate_batch(
        seed_seq, n, inputs["rates"], len(inputs["teams"])
    )
    return _process_generated_batch(goals, tiebreak, inputs)


def run_vectorized(n_seasons, batch_size, seed, inputs):
    """Return total counts[team][final position] over all batches."""
    n_teams = len(inputs["teams"])
    total = np.zeros((n_teams, n_teams), dtype=np.int64)
    for n, seed_seq in batch_seeds(n_seasons, batch_size, seed):
        total += simulate_vectorized_batch(seed_seq, n, inputs)
    return total.tolist()


def main(argv=None):
    args = parse_args(argv, description=__doc__)
    inputs, _, loading_seconds, fitting_seconds = prepare(
        args.data_dir,
        pd.Timestamp(args.as_of),
        args.decay,
        championship=args.championship,
    )

    try:
        node_load = os.getloadavg()[0]
    except (AttributeError, OSError):
        node_load = None

    start = perf_counter()
    counts = run_vectorized(args.seasons, args.batch_size, args.seed, inputs)
    simulation_seconds = perf_counter() - start
    timings = {
        "loading_seconds": loading_seconds,
        "fitting_seconds": fitting_seconds,
        "simulation_seconds": simulation_seconds,
        "node_load": node_load,
    }
    write_results(args.output, "vectorized", 1, args, inputs, counts, timings)
    print(
        f"{len(inputs['fixtures'])} matches left; {args.seasons:,} seasons in "
        f"{simulation_seconds:.2f} s (loading {loading_seconds:.3f} s, "
        f"fitting {fitting_seconds:.3f} s) -> {args.output}"
    )


if __name__ == "__main__":
    main()
