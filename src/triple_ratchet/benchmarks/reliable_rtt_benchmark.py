import statistics
import time

from src.triple_ratchet.benchmarks.helpers.csv_helper import write_results
from src.triple_ratchet.benchmarks.helpers.network_tests_helper import start_test_network, stop_test_network
from src.triple_ratchet.benchmarks.helpers.paths import RESULTS_DIR
from src.triple_ratchet.benchmarks.helpers.ratchet_helper import create_test_states
from src.triple_ratchet.benchmarks.helpers.reliable_transport_helper import ReliableTestEndpoint

INTERVALS = [0, 1, 5, 10, 20]
EXCHANGES = 500
ITERATIONS = 50
SESSION_ID = "test-session"
ROOT_KEY = "00" * 32


RESULTS_FILE = RESULTS_DIR / "reliable_rtt_benchmark_results.csv"


def run_single_rtt_exchange(alice, bob, msg_num):
    '''
        Measures one reliable bidirectional message exchange.

    The measurement includes message encryption, reliable transmission,
    acknowledgement handling, decryption, and application-level delivery.

    :return: float: Round-trip time in milliseconds.
    '''
    plaintext = f"ping-{msg_num}"
    reply = f"pong-{msg_num}"

    start = time.perf_counter_ns()
    alice.send_message(plaintext)
    assert bob.wait_for_message(plaintext)

    bob.send_message(reply)
    assert alice.wait_for_message(reply)

    end = time.perf_counter_ns()

    return (end-start) / 1_000_000


def run_rtt_iteration(interval, iteration):
    '''
    Measures reliable RTT statistics for one PQ interval iteration.

    A fresh test network, ratchet state, and pair of reliable endpoints are
    created for each iteration.

    :param interval: Number of ratchet steps between post-quantum updates.
    :param iteration: Identifier for the benchmark iteration.
    :return: dict: Aggregate RTT measurements for the iteration.
    '''


    network = start_test_network()

    try:
        alice_store, bob_store = create_test_states(
            root_key=ROOT_KEY,
            pq_interval=interval,
        )

        alice = ReliableTestEndpoint(
            "alice",
            "bob",
            network["alice_sock"],
            network["server_addr"],
            alice_store,
        )

        bob = ReliableTestEndpoint(
            "bob",
            "alice",
            network["bob_sock"],
            network["server_addr"],
            bob_store,
        )

        alice.start()
        bob.start()

        rtts = []

        for exchange in range(EXCHANGES):
            # Ensure message identifiers remain unique across iterations.
            message_num = iteration * EXCHANGES + exchange

            rtts.append(
                run_single_rtt_exchange(
                    alice,
                    bob,
                    message_num,
                )
            )

        # Reliable delivery should prevent ratchet-state divergence.
        assert alice.decrypt_failures == 0
        assert bob.decrypt_failures == 0

        return {
            "pq_interval": interval,
            "iteration": iteration,
            "exchanges": EXCHANGES,
            "mean_rtt_ms": statistics.mean(rtts),
            "median_rtt_ms": statistics.median(rtts),
            "min_rtt_ms": min(rtts),
            "max_rtt_ms": max(rtts),
        }

    finally:
        if alice is not None:
            alice.stop()

        if bob is not None:
            bob.stop()

        stop_test_network(network)

def test_reliable_rtt_benchmark():
    '''Benchmarks reliable RTT across all configured PQ intervals.'''
    rows = []

    metrics = [
        "mean_rtt_ms",
        "median_rtt_ms",
        "min_rtt_ms",
        "max_rtt_ms",
    ]
    for interval in INTERVALS:
        print("INTERVAL:", interval)

        results = [
            run_rtt_iteration(interval, iteration)
            for iteration in range(ITERATIONS)
        ]

        row = {
            "pq_interval": interval,
        }

        for metric in metrics:
            row[f"avg_{metric}"] = statistics.mean(
                result[metric]
                for result in results
            )

        rows.append(row)

    write_results(rows, RESULTS_FILE)

if __name__ == "__main__":
    test_reliable_rtt_benchmark()