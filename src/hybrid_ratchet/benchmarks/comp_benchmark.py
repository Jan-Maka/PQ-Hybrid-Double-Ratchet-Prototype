import gc
import time
import tracemalloc
import psutil
import os

from src.hybrid_ratchet.benchmarks.helpers.csv_helper import write_results
from src.hybrid_ratchet.benchmarks.helpers.ratchet_helper import create_test_states, send_test_message, receive_test_message
from src.hybrid_ratchet.benchmarks.network_out_of_order_benchmark import RESULTS_DIR

INTERVALS = [0, 1, 5, 10, 20]
EXCHANGES = 500
BENCHMARK_ITERATIONS = 100
WARMUPS = 10
ROUNDS = 3

RESULT_FILE = RESULTS_DIR / "computational_benchmark_results.csv"

def benchmark_operation(func, iterations=BENCHMARK_ITERATIONS, warmups = WARMUPS):
    '''
    Benchmarks a callable across repeated executions.

    Warm-up executions are performed before measurement. The function records
    elapsed wall-clock time, process CPU time, estimated CPU utilisation, and
    peak Python memory allocation.

    :param func: Callable containing the operation being benchmarked.
    :param iterations: Number of measured executions.
    :param warmups:  Number of unmeasured warm-up executions.
    :return: dict: Timing, CPU, and peak memory measurements for the operation.
    '''

    # Execute warm-up iterations before collecting measurements.
    for _ in range(warmups):
        func()
    gc.collect()

    process = psutil.Process(os.getpid())

    cpu_start = process.cpu_times()
    tracemalloc.start()

    start = time.perf_counter()

    for _ in range(iterations):
        func()

    end = time.perf_counter()

    current, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    cpu_end = process.cpu_times()

    elapsed = end - start

    cpu_time = (
        cpu_end.user - cpu_start.user + cpu_end.system - cpu_start.system
    )

    return {
        "benchmark_iterations": iterations,
        "warmups": warmups,
        "total_time_seconds": round(elapsed, 6),
        "avg_time_seconds": round(elapsed / iterations, 9),
        "cpu_time_seconds": round(cpu_time, 6),
        "cpu_utilisation_percent": round(
            (cpu_time / elapsed) * 100 if elapsed > 0 else 0.0,
            3,
        ),
        "peak_memory_bytes": peak,
    }

def exchange_once(alice_store, bob_store):
    '''Performs one bidirectional encrypted message exchange.'''

    #Alice -> Bob
    packet = send_test_message(alice_store, "test-session", "alice", "bob", "test-message")
    receive_test_message(bob_store, packet)

    #Bob -> Alice
    reply = send_test_message(bob_store, "test-session", "bob", "alice", "test-reply")
    receive_test_message(alice_store, reply)

def run_interval_exchange(interval, exchanges=EXCHANGES):
    '''
    Performs repeated bidirectional exchanges using a PQ ratchet interval.

    :param interval: Number of ratchet steps between post-quantum updates.
    :param exchanges: Number of bidirectional exchanges to perform.
    '''

    alice_store, bob_store = create_test_states(root_key="00" * 32, pq_interval=interval)
    for _ in range(exchanges):
        exchange_once(alice_store, bob_store)

def benchmark_interval(interval, rounds=ROUNDS):
    '''
    Benchmarks a post-quantum ratchet interval over multiple rounds.

    The median result is selected to reduce the influence of unusually fast
    or slow benchmark rounds.

    :param interval:  Post-quantum ratchet interval to benchmark.
    :param rounds:  Number of independent benchmark rounds.
    :return: Median benchmark result ordered by average execution time.
    '''
    results = []
    for _ in range(rounds):
        gc.collect()
        result = benchmark_operation(
            lambda: run_interval_exchange(interval),
            iterations=100,
            warmups=10
        )
        results.append(result)

    # Select the median round to reduce sensitivity to timing outliers.
    results.sort(key=lambda r: r["avg_time_seconds"])
    return results[len(results) // 2]


def test_ratchet_variants():
    '''Benchmarks each configured PQ interval and writes the results to disk.'''
    rows = []

    for interval in INTERVALS:
        print(f"RATCHET INTERVAL {interval}")
        result = benchmark_interval(interval)
        row = {
            "pq_interval": interval,
            "exchanges_per_operation": EXCHANGES,
            "messages_per_operation": EXCHANGES * 2,
            "rounds": ROUNDS,
            **result,
        }
        rows.append(row)
    write_results(rows, RESULT_FILE)

if __name__ == "__main__":
    test_ratchet_variants()