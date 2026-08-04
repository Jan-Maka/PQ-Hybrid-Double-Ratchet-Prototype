import statistics

from src.hybrid_ratchet.benchmarks.helpers.csv_helper import write_results
from src.hybrid_ratchet.benchmarks.helpers.network_tests_helper import start_resilience_network, stop_test_network
from src.hybrid_ratchet.benchmarks.helpers.ratchet_helper import create_test_states, receive_test_message, send_test_message
from src.hybrid_ratchet.benchmarks.helpers.reliable_transport_helper import ReliableTestEndpoint
from src.hybrid_ratchet.benchmarks.reliable_rtt_benchmark import RESULTS_DIR

INTERVALS = [0, 1, 5, 10, 20]
EXCHANGES = 100
ITERATIONS = 20
SESSION_ID = "test-session"
ROOT_KEY = "00" * 32

RESULTS_FILE = RESULTS_DIR / "network_reliable_resilience_results.csv"

NETWORK_PROFILES = {
    "baseline": {"loss_rate": 0.0, "max_jitter_ms": 0},
    "packet_loss": {"loss_rate": 0.05, "max_jitter_ms": 0},
    "jitter": {"loss_rate": 0.0, "max_jitter_ms": 20},
    "combined": {"loss_rate": 0.05, "max_jitter_ms": 20},
}

def combine_metrics(alice, bob):
    '''Combines transport metrics from both reliable endpoints.'''
    alice_metrics = alice.transport.get_metrics()
    bob_metrics = bob.transport.get_metrics()
    return {
        key: alice_metrics[key] + bob_metrics[key]
        for key in alice_metrics
    }

def run_resilience_iteration(interval, profile):
    '''
    Evaluates reliable protocol behaviour under a network impairment profile.

    Repeated bidirectional exchanges are attempted while the relay applies
    packet loss and jitter. The test records exchange success, retransmissions,
    acknowledgement timeouts, and decryption failures.

    :param interval: Number of ratchet steps between post-quantum updates.
    :param profile: Network profile containing packet-loss and jitter settings.
    :return: dict: Reliable transport and message-exchange measurements.
    '''
    network = start_resilience_network(profile)
    alice_store, bob_store = create_test_states(
        root_key=ROOT_KEY,
        pq_interval=interval,
    )

    alice = ReliableTestEndpoint(
        username="alice",
        peer_username="bob",
        sock=network["alice_sock"],
        server_addr=network["server_addr"],
        ratchet_store=alice_store,
    )

    bob = ReliableTestEndpoint(
        username="bob",
        peer_username="alice",
        sock=network["bob_sock"],
        server_addr=network["server_addr"],
        ratchet_store=bob_store,
    )

    attempted_exchanges = 0
    successful_exchanges = 0

    alice.start()
    bob.start()

    try:
        for exchange in range(EXCHANGES):
            attempted_exchanges += 1

            alice_plaintext = f"alice-msg-{exchange}"

            try:
                alice.send_message(alice_plaintext)
            except TimeoutError:
                continue

            if not bob.wait_for_message(alice_plaintext):
                continue

            bob_plaintext = f"bob-msg-{exchange}"

            try:
                bob.send_message(bob_plaintext)
            except TimeoutError:
                continue

            if not alice.wait_for_message(bob_plaintext):
                continue

                # An exchange succeeds only when both directions are delivered.
            successful_exchanges += 1
    finally:
        alice.stop()
        bob.stop()
        stop_test_network(network)

    failed_exchanges = attempted_exchanges - successful_exchanges
    transport = combine_metrics(alice, bob)
    decrypt_failures = alice.decrypt_failures + bob.decrypt_failures
    successful_decryptions = alice.successful_decryptions + bob.successful_decryptions

    return {
        "attempted_exchanges": attempted_exchanges,
        "successful_exchanges": successful_exchanges,
        "failed_exchanges": failed_exchanges,
        "message_packets_sent": transport["message_packets_sent"],
        "ack_packets_sent": transport["ack_packets_sent"],
        "ratchet_update_retransmissions": transport["ratchet_update_retransmissions"],
        "ack_timeouts": transport["ack_timeouts"],
        "decrypt_failures": decrypt_failures,
        "exchange_success_rate": successful_exchanges / attempted_exchanges,
        "decrypt_success_rate":
            (
                successful_decryptions
                / (successful_decryptions + decrypt_failures)
                if successful_decryptions + decrypt_failures > 0
                else 0
            ),
    }


def test_reliable_network_resilience():
    '''
    Measures reliable protocol resilience across PQ intervals and network
    impairment profiles.
    '''
    rows = []

    metrics = [
        "attempted_exchanges",
        "successful_exchanges",
        "failed_exchanges",
        "message_packets_sent",
        "ack_packets_sent",
        "ratchet_update_retransmissions",
        "ack_timeouts",
        "decrypt_failures",
        "exchange_success_rate",
        "decrypt_success_rate",
    ]

    for interval in INTERVALS:
        for profile_name, profile in NETWORK_PROFILES.items():
            print("INTERVAL:", interval, "PROFILE:", profile_name)
            results = [
                run_resilience_iteration(interval, profile)
                for _ in range(ITERATIONS)
            ]

            row = {
                "pq_interval": interval,
                "network_profile": profile_name,
                "loss_rate": profile["loss_rate"],
                "max_jitter_ms":
                    profile["max_jitter_ms"],
            }

            for metric_name in metrics:
                output_name = (
                    "avg_retransmissions_per_update"
                    if metric_name == "average_retransmissions_per_update"
                    else f"avg_{metric_name}"
                )

                row[output_name] = statistics.mean(result[metric_name] for result in results)

            rows.append(row)
    write_results(rows, RESULTS_FILE)

if __name__ == "__main__":
    test_reliable_network_resilience()