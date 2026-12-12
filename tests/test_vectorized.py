import numpy as np
import pytest

from src.baseline import run_baseline
from src.vectorized import (
    _apply_fixtures,
    _process_generated_batch,
    _rank_seasons,
    run_vectorized,
)


def small_inputs(rates=1.4):
    n_teams = 4
    fixtures = [(home, away) for home in range(n_teams) for away in range(n_teams)
                if home != away]
    return {
        "teams": ["A", "B", "C", "D"],
        "table": [[9, 9, 0], [6, 6, 0], [3, 3, 0], [0, 0, 0]],
        "fixtures": fixtures,
        "rates": np.full((len(fixtures), 2), rates),
    }


def test_matches_baseline_across_multiple_batches_and_partial_final_batch():
    inputs = small_inputs()
    assert run_vectorized(53, 10, 42, inputs) == run_baseline(53, 10, 42, inputs)


@pytest.mark.parametrize("seed", [1, 42, 2026])
def test_matches_baseline_for_multiple_seeds(seed):
    inputs = small_inputs()
    assert run_vectorized(37, 8, seed, inputs) == run_baseline(37, 8, seed, inputs)


def test_zero_goal_rates_match_baseline():
    inputs = small_inputs(rates=0.0)
    assert run_vectorized(17, 5, 1, inputs) == run_baseline(17, 5, 1, inputs)


def test_single_season_matches_baseline():
    inputs = small_inputs()
    assert run_vectorized(1, 10, 2026, inputs) == run_baseline(1, 10, 2026, inputs)


def test_ranking_keys_and_stable_team_order_match_baseline():
    standings = np.array([[
        [10, 10, 5],
        [10, 12, 7],
        [10, 12, 7],
        [11, 0, 0],
        [10, 20, 15],
        [10, 12, 7],
        [10, 30, 26],
        [9, 40, 0],
    ]], dtype=np.int64)
    tiebreak = np.array([[0.0, 0.5, 0.9, 0.0, 0.1, 0.5, 1.0, 1.0]])

    ranked = _rank_seasons(standings, tiebreak)[0].tolist()

    assert ranked == [3, 4, 2, 1, 5, 0, 6, 7]


def test_repeated_team_appearances_accumulate_all_fixture_results():
    fixtures = [(0, 1), (0, 2), (3, 0), (0, 1)]
    goals = np.array([[[2, 0], [1, 1], [0, 3], [0, 1]]], dtype=np.int8)
    standings = np.zeros((1, 4, 3), dtype=np.int64)

    result = _apply_fixtures(standings, fixtures, goals)

    assert result.tolist() == [[[7, 6, 2], [3, 1, 2], [1, 1, 1], [0, 0, 3]]]


def test_every_team_and_position_is_counted_once_per_season():
    counts = run_vectorized(123, 17, 7, small_inputs())

    assert all(sum(team_counts) == 123 for team_counts in counts)
    assert all(sum(position_counts) == 123 for position_counts in zip(*counts))


def test_generated_batch_counts_match_baseline_when_team_appears_repeatedly():
    inputs = {
        "teams": ["A", "B", "C", "D"],
        "table": [[0, 0, 0] for _ in range(4)],
        "fixtures": [(0, 1), (0, 2), (3, 0), (0, 1)],
        "rates": np.full((4, 2), 1.1),
    }

    assert run_vectorized(19, 6, 12, inputs) == run_baseline(19, 6, 12, inputs)


def test_generated_batch_is_counted_by_positions_once():
    inputs = small_inputs()
    counts = _process_generated_batch(
        np.zeros((3, len(inputs["fixtures"]), 2), dtype=np.int8),
        np.array([[0.1, 0.2, 0.3, 0.4]] * 3),
        inputs,
    )

    assert np.all(counts.sum(axis=0) == 3)
    assert np.all(counts.sum(axis=1) == 3)
