import statistics
import time

from src.triple_ratchet.benchmarks.helpers.paths import RESULTS_DIR
from src.triple_ratchet.protocol.packet import Packet
from src.triple_ratchet.benchmarks.helpers.network_tests_helper import start_test_network, stop_test_network
from src.triple_ratchet.benchmarks.helpers.ratchet_helper import send_test_message, receive_test_message, create_test_states
from src.triple_ratchet.benchmarks.size_benchmark import write_results

INTERVALS = [0, 1, 5, 10, 20]
EXCHANGES = 500
ITERATIONS = 50
SESSION_ID = "test-session"
ROOT_KEY = "00" * 32

RESULTS_FILE = RESULTS_DIR / "rtt_benchmark_results.csv"

def recv_relayed_packet(sock):
    '''Receives and deserialises a packet relayed by the test server.'''
    data, _ = sock.recvfrom(65535)
    return Packet.from_bytes(data)

def run_single_rtt_exchange(network, alice_store, bob_store, message_num):
    '''
    Measures the round-trip time of one bidirectional message exchange.

    The measurement begins before Alice constructs and sends a message and
    ends after Alice receives and decrypts Bob's reply.

    :param network: Test-network sockets and server address.
    :param alice_store: Alice's ratchet state store.
    :param bob_store: Bob's ratchet state store.
    :param message_num: Identifier used to construct unique test messages.

    :return: float: Round-trip time in milliseconds.
    '''
    plaintext = f"ping-{message_num}"
    reply = f"pong-{message_num}"

    start = time.perf_counter_ns()

    # Alice encrypts and sends a message through the relay server.
    alice_packet = send_test_message(alice_store, SESSION_ID, "alice", "bob", plaintext)
    network["alice_sock"].sendto(alice_packet.to_bytes(), network["server_addr"])

    # Bob receives and decrypts Alice's message.
    bob_received_packet = recv_relayed_packet(network["bob_sock"])
    bob_plaintext = receive_test_message(bob_store, bob_received_packet)

    assert bob_plaintext == plaintext

    # Bob encrypts and sends a reply to Alice.
    bob_reply_packet = send_test_message(bob_store, SESSION_ID, "bob", "alice", reply)
    network["bob_sock"].sendto(bob_reply_packet.to_bytes(), network["server_addr"])

    # Alice receives and decrypts the reply, completing the round trip.
    alice_received_packet = recv_relayed_packet(network["alice_sock"])
    alice_plaintext = receive_test_message(alice_store, alice_received_packet)

    end = time.perf_counter_ns()

    assert alice_plaintext == reply

    return (end-start) / 1_000_000

def run_rtt_iteration(interval, iteration):
    '''
    Measures RTT statistics for one benchmark iteration.

    A fresh test network and pair of ratchet states are created for the
    specified post-quantum update interval.

    :param interval: Number of ratchet steps between post-quantum updates.
    :param iteration: Identifier of the benchmark iteration.

    :return: dict: Aggregate RTT statistics for the iteration.
    '''
    network = start_test_network()

    try:
        alice_store, bob_store = create_test_states(
            root_key=ROOT_KEY,
            pq_interval=interval,
        )

        rtts = []

        for exchange in range(EXCHANGES):

            rtts.append(
                run_single_rtt_exchange(
                    network,
                    alice_store,
                    bob_store,
                    exchange,
                )
            )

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
        # Ensure all sockets and the relay thread are closed after each run.
        stop_test_network(network)


def test_rtt_ratchet_benchmark():
    '''Benchmarks round-trip latency for each configured PQ interval.'''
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

        # Average each per-iteration statistic across all benchmark runs.
        for metric in metrics:
            row[f"avg_{metric}"] = statistics.mean(
                result[metric]
                for result in results
            )
        rows.append(row)

    write_results(rows, RESULTS_FILE)

if __name__ == "__main__":
    test_rtt_ratchet_benchmark()