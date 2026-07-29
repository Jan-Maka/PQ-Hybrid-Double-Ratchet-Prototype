import socket
import statistics

from src.triple_ratchet.benchmarks.helpers.paths import RESULTS_DIR
from src.triple_ratchet.protocol.packet import Packet
from src.triple_ratchet.benchmarks.helpers.csv_helper import write_results
from src.triple_ratchet.benchmarks.helpers.network_tests_helper import (
    start_resilience_network,
    stop_test_network,
)
from src.triple_ratchet.benchmarks.helpers.ratchet_helper import (
    create_test_states,
    receive_test_message,
    send_test_message,
)

INTERVALS = [0, 1, 5, 10, 20]
EXCHANGES = 100
ITERATIONS = 20
SESSION_ID = "test-session"
ROOT_KEY = "00" * 32
SOCKET_TIMEOUT_SECONDS = 0.2

RESULTS_FILE = RESULTS_DIR / "network_resilience_results.csv"

NETWORK_PROFILES = {
    "baseline": {"loss_rate": 0.0, "max_jitter_ms": 0},
    "packet_loss": {"loss_rate": 0.05, "max_jitter_ms": 0},
    "jitter": {"loss_rate": 0.0, "max_jitter_ms": 20},
    "combined": {"loss_rate": 0.05, "max_jitter_ms": 20},
}

def receive_packet(sock):
    '''Receives and deserialises a packet from a UDP socket.'''
    data, _ = sock.recvfrom(65535)
    return Packet.from_bytes(data)


def receive_and_decrypt(sock, store, expected_plaintext):
    '''
    Receives and decrypts one packet.

    :return: tuple[bool, bool] A pair indicating whether a packet arrived and whether its
    decrypted plaintext matchet the expected value
    '''
    try:
        packet = receive_packet(sock)
    except socket.timeout:
        return False, False

    try:
        plaintext = receive_test_message(store, packet)
    except Exception:
        return True, False

    return True, plaintext == expected_plaintext


def run_resilience_iteration(interval, profile):
    '''
    Evaluates protocol behaviour under a network impairment profile.

    Repeated bidirectional exchanges are attempted while the relay server
    introduces the configured packet loss and jitter. Packet delivery,
    decryption success, and complete exchange success are measured.


    :param interval: Number of ratchet steps between post-quantum updates.
    :param profile: Network profile containing packet-loss and jitter settings.
    :return: dict: Delivery, decryption, and exchange-success measurements.
    '''

    network = start_resilience_network(profile)

    attempted_exchanges = 0
    successful_exchanges = 0
    failed_exchanges = 0

    message_packets_sent = 0
    packets_received = 0
    successful_decryptions = 0
    decrypt_failures = 0

    try:
        network["alice_sock"].settimeout(SOCKET_TIMEOUT_SECONDS)
        network["bob_sock"].settimeout(SOCKET_TIMEOUT_SECONDS)

        alice_store, bob_store = create_test_states(
            root_key=ROOT_KEY,
            pq_interval=interval,
        )

        for i in range(EXCHANGES):
            attempted_exchanges += 1

            alice_to_bob_success = False
            bob_to_alice_success = False


            # Alice sends an encrypted message to Bob.
            alice_plaintext = f"alice-msg-{i}"

            alice_packet = send_test_message(
                alice_store,
                SESSION_ID,
                "alice",
                "bob",
                alice_plaintext,
            )

            message_packets_sent += 1

            network["alice_sock"].sendto(
                alice_packet.to_bytes(),
                network["server_addr"],
            )

            try:
                packet_arrived, decrypt_ok = receive_and_decrypt(
                    network["bob_sock"],
                    bob_store,
                    alice_plaintext,
                )
            except socket.timeout:
                packet_arrived = False
                decrypt_ok = False
            except Exception:
                packet_arrived = True
                decrypt_ok = False

            if packet_arrived:
                packets_received += 1

                if decrypt_ok:
                    successful_decryptions += 1
                    alice_to_bob_success = True
                else:
                    decrypt_failures += 1

            # Bob sends independently, even if Alice's message was lost or could not
            # be decrypted. This allows each transmission direction to be measured.

            bob_plaintext = f"bob-msg-{i}"

            bob_packet = send_test_message(
                bob_store,
                SESSION_ID,
                "bob",
                "alice",
                bob_plaintext,
            )

            message_packets_sent += 1

            network["bob_sock"].sendto(
                bob_packet.to_bytes(),
                network["server_addr"],
            )

            try:
                packet_arrived, decrypt_ok = receive_and_decrypt(
                    network["alice_sock"],
                    alice_store,
                    bob_plaintext,
                )
            except socket.timeout:
                packet_arrived = False
                decrypt_ok = False
            except Exception:
                packet_arrived = True
                decrypt_ok = False

            if packet_arrived:
                packets_received += 1

                if decrypt_ok:
                    successful_decryptions += 1
                    bob_to_alice_success = True
                else:
                    decrypt_failures += 1

            # An exchange succeeds only when both directions decrypt successfully.
            exchange_success = (
                alice_to_bob_success
                and bob_to_alice_success
            )

            if exchange_success:
                successful_exchanges += 1
            else:
                failed_exchanges += 1

    finally:
        stop_test_network(network)

    return {
        "attempted_exchanges": attempted_exchanges,
        "successful_exchanges": successful_exchanges,
        "failed_exchanges": failed_exchanges,

        "message_packets_sent": message_packets_sent,
        "successful_decryptions": successful_decryptions,

        # This benchmark benchmarks the unreliable implementation without
        # acknowledgement-based ratchet-update retransmission.
        "ack_packets_sent": 0,
        "ratchet_update_retransmissions": 0,
        "ack_timeouts": 0,

        "decrypt_failures": decrypt_failures,

        "exchange_success_rate": (
            successful_exchanges / attempted_exchanges
            if attempted_exchanges > 0
            else 0.0
        ),


        "decrypt_success_rate": (
            successful_decryptions / packets_received
            if packets_received > 0
            else 0.0
        ),
    }

def test_network_resilience_behaviour():
    '''
    Measures unreliable protocol behaviour across PQ intervals and network
    impairment profiles.
    :return:
    '''
    rows = []

    metric_names = [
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
                "max_jitter_ms": profile["max_jitter_ms"],
            }

            for metric_name in metric_names:
                row[f"avg_{metric_name}"] = statistics.mean(result[metric_name] for result in results)

            rows.append(row)

    write_results(rows, RESULTS_FILE)


if __name__ == "__main__":
    test_network_resilience_behaviour()