"""Process-pool simulation: run each deterministic batch in a worker process.

Example:
    python -m src.pool --as-of 2026-11-14 --seasons 1000 --workers 4 \\
        --output results/test-pool-run
"""
import os
from concurrent.futures import ProcessPoolExecutor, as_completed
from multiprocessing import get_context
from queue import Empty
from time import perf_counter

import pandas as pd

from .baseline import add_counts, parse_args, prepare, write_results
from .simulate import batch_seeds, simulate_batch


_pool_inputs = None
_pool_start_event = None


def _initialize_pool_worker(inputs, ready_queue, start_event):
    global _pool_inputs, _pool_start_event
    _pool_inputs = inputs
    _pool_start_event = start_event
    ready_queue.put(os.getpid())


def _pool_warmup():
    _pool_start_event.wait()


def _simulate_initialized_batch(n, seed_seq):
    start = perf_counter()
    counts = simulate_batch(seed_seq, n, _pool_inputs)
    return counts, perf_counter() - start, os.getpid()


def _validate_workers(workers):
    if workers < 1:
        raise ValueError("--workers must be a positive integer")

    allocation = os.environ.get("SLURM_CPUS_PER_TASK")
    if allocation is None:
        return
    try:
        allocated_workers = int(allocation)
    except ValueError as error:
        raise ValueError(
            f"SLURM_CPUS_PER_TASK must be a positive integer; got {allocation!r}"
        ) from error
    if allocated_workers < 1:
        raise ValueError(
            f"SLURM_CPUS_PER_TASK must be a positive integer; got {allocation!r}"
        )
    if workers > allocated_workers:
        raise ValueError(
            f"--workers ({workers}) exceeds the Slurm allocation "
            f"SLURM_CPUS_PER_TASK ({allocated_workers})"
        )


def run_pool(n_seasons, batch_size, seed, inputs, workers, batch_timings=None):
    """Return counts and separate pool-startup and batch-simulation timings."""
    _validate_workers(workers)

    n_teams = len(inputs["teams"])
    total = [[0] * n_teams for _ in range(n_teams)]
    batches = batch_seeds(n_seasons, batch_size, seed)
    context = get_context()
    ready_queue = context.Queue()
    start_event = context.Event()

    try:
        start = perf_counter()
        with ProcessPoolExecutor(
            max_workers=workers,
            mp_context=context,
            initializer=_initialize_pool_worker,
            initargs=(inputs, ready_queue, start_event),
        ) as executor:
            warmup_futures = [executor.submit(_pool_warmup) for _ in range(workers)]
            try:
                for _ in range(workers):
                    ready_queue.get(timeout=60)
            except Empty as error:
                start_event.set()
                raise RuntimeError("Timed out while starting process pool workers") from error
            start_event.set()
            for future in warmup_futures:
                future.result()
            pool_startup_seconds = perf_counter() - start

            start = perf_counter()
            futures = [
                executor.submit(_simulate_initialized_batch, n, seed_seq)
                for n, seed_seq in batches
            ]
            for future in as_completed(futures):
                counts, batch_seconds, worker_pid = future.result()
                add_counts(total, counts)
                if batch_timings is not None:
                    batch_timings.append({
                        "worker_pid": worker_pid,
                        "batch_seconds": batch_seconds,
                        "completion_seconds": perf_counter() - start,
                    })
            simulation_seconds = perf_counter() - start
    finally:
        ready_queue.close()
        ready_queue.join_thread()

    return total, pool_startup_seconds, simulation_seconds


def main(argv=None):
    args = parse_args(argv, workers=True, description=__doc__)
    _validate_workers(args.workers)

    inputs, model, loading, fitting = prepare(
        args.data_dir,
        pd.Timestamp(args.as_of),
        args.decay,
        championship=args.championship,
    )
    node_load = os.getloadavg()[0]
    batch_timings = []
    counts, pool_startup, simulation = run_pool(
        args.seasons, args.batch_size, args.seed, inputs, args.workers,
        batch_timings=batch_timings
    )

    timings = {
        "loading_seconds": loading,
        "fitting_seconds": fitting,
        "pool_startup_seconds": pool_startup,
        "simulation_seconds": simulation,
        "node_load": node_load,
    }
    write_results(args.output, "pool", args.workers, args, inputs, counts, timings)
    pd.DataFrame(batch_timings).to_csv(
        args.output / "batch_timings.csv", index=False
    )
    print(
        f"{len(inputs['fixtures'])} matches left; {args.seasons:,} seasons in "
        f"{simulation:.2f} s (pool startup {pool_startup:.3f} s, "
        f"loading {loading:.3f} s, fitting {fitting:.3f} s) -> {args.output}"
    )


if __name__ == "__main__":
    main()