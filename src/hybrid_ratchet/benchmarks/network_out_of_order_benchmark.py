import socket
import statistics
import time
from concurrent.futures import ThreadPoolExecutor

from src.hybrid_ratchet.benchmarks.reliable_resilience_benchmark import RESULTS_DIR
from src.hybrid_ratchet.protocol.packet import Packet
from src.hybrid_ratchet.benchmarks.helpers.csv_helper import write_results
from src.hybrid_ratchet.benchmarks.helpers.network_tests_helper import start_out_of_order_network, stop_test_network
from src.hybrid_ratchet.benchmarks.helpers.ratchet_helper import create_test_states, send_test_message, receive_test_message

INTERVALS = [0, 1, 5, 10, 20]
REORDER_WINDOWS = [1, 2, 5, 10, 20, 50]
BURSTS = 100
ITERATIONS = 20


SESSION_ID = "test-session"
ROOT_KEY = "00" * 32
RECEIVE_TIMEOUT_SECONDS = 5.0
SEND_SPACING_SECONDS = 0.001

RESULTS_FILE = RESULTS_DIR / "network_out_of_order_results.csv"

def establish_receiving_chain(network, alice_store, bob_store):
    '''
    Establishes the initial receiving chain before out-of-order testing.

    The first asymmetric-ratchet message is delivered in order so that
    subsequent messages exercise only skipped-message-key behaviour.
    '''
    plaintext = "chain-establishment-message"

    packet = send_test_message(alice_store, SESSION_ID, "alice", "bob",plaintext)

    network["server_sock"].sendto(packet.to_bytes(), network["bob_addr"],)
    data, _ = network["bob_sock"].recvfrom(65535)
    received_packet = Packet.from_bytes(data)
    received_plaintext = receive_test_message(bob_store, received_packet)

    if plaintext != received_plaintext:
        raise AssertionError("Failed to establish receiving chain")


def receive_reordered_window(sock, receiver_store,expected_by_msg_num,):
    '''
    Receives and decrypts one deterministic out-of-order message window.

    The function processes packets until every expected message in the
    current reorder window has been received or the receive timeout expires.
    It verifies message integrity, records decryption outcomes, tracks the
    observed arrival order, and measures the maximum number of skipped
    message keys stored during processing.

    :param sock: UDP socket used to receive packets.
    :param receiver_store: Ratchet state store used for message decryption.
    :param expected_by_msg_num: Mapping from expected message numbers to their corresponding
            plaintext values.

    :return: dict: Delivery, decryption, ordering, and skipped-key metrics for the
    processed reorder window.

    :raises: AssertionError: If a packet from outside the current reorder window is received,
    a duplicate packet is detected, or the window is incomplete when processing finishes.
    '''
    expected_msg_nums = set(expected_by_msg_num)
    received_msg_nums = set()

    messages_decrypted = 0
    decrypt_failures = 0
    plaintext_mismatches = 0
    arrival_msg_nums = []
    max_skipped_keys_stored = 0

    deadline = time.monotonic() + RECEIVE_TIMEOUT_SECONDS

    while (
        len(received_msg_nums) < len(expected_msg_nums)
        and time.monotonic() < deadline
    ):
        try:
            data, _ = sock.recvfrom(65535)
        except socket.timeout:
            continue
        except OSError:
            break

        packet = Packet.from_bytes(data)
        header = packet.payload["header"]
        msg_num = header["msg_num"]

        # A packet from an earlier/later window would invalidate the
        # deterministic per-window measurement.
        if msg_num not in expected_msg_nums:
            raise AssertionError(
                "Packet arrived outside the current reorder window: "
                f"msg_num={msg_num}, "
                f"expected={sorted(expected_msg_nums)}"
            )

        if msg_num in received_msg_nums:
            raise AssertionError(
                f"Duplicate packet received: msg_num={msg_num}"
            )

        received_msg_nums.add(msg_num)
        arrival_msg_nums.append(msg_num)

        try:
            plaintext = receive_test_message(
                receiver_store,
                packet,
            )

            expected_plaintext = expected_by_msg_num[msg_num]

            if plaintext == expected_plaintext:
                messages_decrypted += 1
            else:
                plaintext_mismatches += 1

        except Exception as error:
            decrypt_failures += 1

            state = receiver_store.get_state(SESSION_ID)

            print(
                "RECEIVE FAILURE:",
                f"msg_num={msg_num}",
                f"n_recv={state.n_recv}",
                f"stored_keys={len(state.skipped_message_keys)}",
                f"error={type(error).__name__}: {error}",
            )

        state = receiver_store.get_state(SESSION_ID)
        max_skipped_keys_stored = max(
            max_skipped_keys_stored,
            len(state.skipped_message_keys),
        )

    missing_msg_nums = expected_msg_nums - received_msg_nums

    if missing_msg_nums:
        raise AssertionError(
            "Incomplete reorder window: "
            f"expected={len(expected_msg_nums)}, "
            f"received={len(received_msg_nums)}, "
            f"missing={sorted(missing_msg_nums)}"
        )

    return {
        "messages_received": len(received_msg_nums),
        "messages_decrypted": messages_decrypted,
        "decrypt_failures": decrypt_failures,
        "plaintext_mismatches": plaintext_mismatches,
        "arrival_msg_nums": arrival_msg_nums,
        "max_skipped_keys_stored": max_skipped_keys_stored,
    }

def order_metrics(arrival_msg_nums):
    '''Calculates ordering statistics from the observed arrival sequence.'''
    if not arrival_msg_nums:
        return {
            "out_of_order_messages": 0,
            "max_reorder_distance": 0,
        }

    expected_order = sorted(arrival_msg_nums)
    expected_positions = {
        msg_num: position for position, msg_num in enumerate(expected_order)
    }

    out_of_order_messages = 0
    max_reorder_distance = 0

    for arrival_position, msg_num in enumerate(arrival_msg_nums):
        displacement = abs(arrival_position - expected_positions[msg_num])

        if displacement > 0:
            out_of_order_messages += 1

        max_reorder_distance = max(max_reorder_distance, displacement)

    return {
        "out_of_order_messages": out_of_order_messages,
        "max_reorder_distance": max_reorder_distance,
    }

def run_out_of_order_iteration(interval, window_size):
    if BURSTS % window_size != 0:
        raise ValueError(
            "BURSTS must be divisible by window_size so the relay only "
            "receives complete deterministic windows"
        )

    network = start_out_of_order_network(window_size)
    time.sleep(0.05)

    total_messages_received = 0
    total_messages_decrypted = 0
    total_decrypt_failures = 0
    total_plaintext_mismatches = 0

    all_arrival_msg_nums = []
    max_skipped_keys_stored = 0

    try:
        network["alice_sock"].settimeout(0.2)
        network["bob_sock"].settimeout(0.2)

        alice_store, bob_store = create_test_states(
            root_key=ROOT_KEY,
            pq_interval=interval,
        )

        # Deliver the first asymmetric-ratchet message in order so that the
        # receiving chain is established before reordering begins.
        establish_receiving_chain(
            network,
            alice_store,
            bob_store,
        )

        messages_remaining = BURSTS
        next_message_index = 0


        with ThreadPoolExecutor(max_workers=1) as executor:
            while messages_remaining > 0:
                expected_by_msg_num = {}
                packets_to_send = []

                # Build the entire window before starting delivery.
                for _ in range(window_size):
                    plaintext = f"alice-msg-{next_message_index}"

                    packet = send_test_message(
                        alice_store,
                        SESSION_ID,
                        "alice",
                        "bob",
                        plaintext,
                    )

                    header = packet.payload["header"]
                    msg_num = header["msg_num"]

                    expected_by_msg_num[msg_num] = plaintext
                    packets_to_send.append(packet.to_bytes())

                    next_message_index += 1

                # Start Bob's receiver before Alice sends the window.
                receive_future = executor.submit(
                    receive_reordered_window,
                    network["bob_sock"],
                    bob_store,
                    expected_by_msg_num,
                )

                # Send exactly one complete reorder window.
                for packet_bytes in packets_to_send:
                    network["alice_sock"].sendto(
                        packet_bytes,
                        network["server_addr"],
                    )

                    time.sleep(SEND_SPACING_SECONDS)

                # Strict barrier: do not send the next window until this
                # window has been completely received and processed.
                window_result = receive_future.result(
                    timeout=RECEIVE_TIMEOUT_SECONDS + 1.0
                )

                total_messages_received += (
                    window_result["messages_received"]
                )
                total_messages_decrypted += (
                    window_result["messages_decrypted"]
                )
                total_decrypt_failures += (
                    window_result["decrypt_failures"]
                )
                total_plaintext_mismatches += (
                    window_result["plaintext_mismatches"]
                )

                all_arrival_msg_nums.extend(
                    window_result["arrival_msg_nums"]
                )

                max_skipped_keys_stored = max(
                    max_skipped_keys_stored,
                    window_result["max_skipped_keys_stored"],
                )

                messages_remaining -= window_size

    finally:
        stop_test_network(network)

    ordering = order_metrics(all_arrival_msg_nums)

    messages_sent = BURSTS

    return {
        "messages_sent": messages_sent,
        "messages_received": total_messages_received,
        "messages_missing": (
            messages_sent - total_messages_received
        ),
        "messages_decrypted": total_messages_decrypted,
        "decrypt_failures": total_decrypt_failures,
        "plaintext_mismatches": total_plaintext_mismatches,
        "out_of_order_messages": (
            ordering["out_of_order_messages"]
        ),
        "max_reorder_distance": (
            ordering["max_reorder_distance"]
        ),
        "max_skipped_keys_stored": max_skipped_keys_stored,
        "delivery_rate": (
            total_messages_received / messages_sent
            if messages_sent > 0
            else 0.0
        ),
        "decrypt_success_rate": (
            total_messages_decrypted
            / total_messages_received
            if total_messages_received > 0
            else 0.0
        ),
    }

def test_window_out_of_order_delivery():
    '''Measures out-of-order delivery across PQ intervals and reorder windows.'''
    rows = []

    metrics = [
        "messages_sent",
        "messages_received",
        "messages_missing",
        "messages_decrypted",
        "decrypt_failures",
        "plaintext_mismatches",
        "out_of_order_messages",
        "max_reorder_distance",
        "max_skipped_keys_stored",
        "delivery_rate",
        "decrypt_success_rate",
    ]

    for interval in INTERVALS:
        for window_size in REORDER_WINDOWS:
            print(
                "INTERVAL:", interval,
                "REORDER WINDOW:", window_size,
            )

            iteration_results = [
                run_out_of_order_iteration(
                    interval,
                    window_size,
                )
                for _ in range(ITERATIONS)
            ]

            row = {
                "pq_interval": interval,
                "reorder_window": window_size,
                "burst_size": BURSTS,
            }

            for metric in metrics:
                row[f"avg_{metric}"] = statistics.mean(
                    result[metric]
                    for result in iteration_results
                )

            rows.append(row)

    write_results(rows, RESULTS_FILE)

if __name__ == "__main__":
    test_window_out_of_order_delivery()