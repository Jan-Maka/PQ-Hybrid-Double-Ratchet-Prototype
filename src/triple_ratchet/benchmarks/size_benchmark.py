import json

from src.triple_ratchet.benchmarks.helpers.csv_helper import write_results
from src.triple_ratchet.benchmarks.helpers.paths import RESULTS_DIR
from src.triple_ratchet.benchmarks.helpers.ratchet_helper import create_test_states, send_test_message, receive_test_message

INTERVALS = [0, 1, 2, 5, 10, 20]
EXCHANGES = 500

RESULTS_FILE = RESULTS_DIR / "packet_size_benchmark_results.csv"

def summarise(values):
    '''Returns the minimum, maximum, and average of a sequence of values.'''
    if not values:
        return {
            "min": 0,
            "max": 0,
            "avg": 0,
        }
    return {
        "min": min(values),
        "max": max(values),
        "avg": sum(values)/len(values),
    }

def record_packet_sizes(packet, measurements):
    '''
    Records the encoded sizes of a packet and its principal components.

    Packets are also classified according to whether they contain a
    post-quantum ciphertext.
    '''
    header = packet.payload["header"]
    message = packet.payload["message"]

    packet_size = len(packet.to_bytes())
    header_size = len(json.dumps(header).encode("utf-8"))
    message_size = len(json.dumps(message).encode("utf-8"))
    ciphertext_size = len(message["ciphertext"])
    nonce_size = len(message["nonce"])

    measurements["packet_sizes"].append(packet_size)
    measurements["header_sizes"].append(header_size)
    measurements["message_sizes"].append(message_size)
    measurements["ciphertext_sizes"].append(ciphertext_size)
    measurements["nonce_sizes"].append(nonce_size)

    # Separate PQ and non-PQ packets to measure the overhead introduced
    # by transmitting an ML-KEM ciphertext.
    if header["pq_ct"] is not None:
        measurements["pq_packet_sizes"].append(packet_size)
    else:
        measurements["non_pq_packet_sizes"].append(packet_size)

def run_packet_size_exchange(interval, exchanges=500):
    '''
    Measures packet sizes across repeated bidirectional message exchanges.

    :param interval: Number of ratchet steps between post-quantum updates.
    :param exchanges: Number of bidirectional message exchanges to perform.

    :return: dict: Aggregated packet counts and size statistics.
    '''
    alice_store, bob_store = create_test_states(root_key="00"*32, pq_interval=interval)

    measurements = {
        "packet_sizes": [],
        "header_sizes" : [],
        "message_sizes" : [],
        "ciphertext_sizes" : [],
        "nonce_sizes" : [],
        "pq_packet_sizes" : [],
        "non_pq_packet_sizes" : [],
    }


    for i in range(exchanges):
        packet = send_test_message(alice_store, "test-session", "alice", "bob", f"send{i}")
        record_packet_sizes(packet, measurements)
        receive_test_message(bob_store, packet)

        packet = send_test_message(bob_store, "test-session", "bob", "alice", f"reply{i}")
        record_packet_sizes(packet, measurements)
        receive_test_message(alice_store, packet)

    return {
        "pq_interval": interval,
        "exchanges": exchanges,
        "messages": exchanges * 2,
        "total_bytes": sum(measurements["packet_sizes"]),
        "pq_packets": len(measurements["pq_packet_sizes"]),
        "non_pq_packets": len(measurements["non_pq_packet_sizes"]),
        "packet_size": summarise(measurements["packet_sizes"]),
        "header_size": summarise(measurements["header_sizes"]),
        "message_size": summarise(measurements["message_sizes"]),
        "ciphertext_size": summarise(measurements["ciphertext_sizes"]),
        "nonce_size": summarise(measurements["nonce_sizes"]),
        "pq_packet_size": summarise(measurements["pq_packet_sizes"]),
        "non_pq_packet_size": summarise(
            measurements["non_pq_packet_sizes"]
        ),
    }

def flatten_result(result):
    '''Flattens nested size summaries into one CSV-compatible row.'''
    row = {
        "pq_interval": result["pq_interval"],
        "exchanges": result["exchanges"],
        "messages": result["messages"],
        "total_bytes": result["total_bytes"],
        "pq_packets": result["pq_packets"],
        "non_pq_packets": result["non_pq_packets"],
    }

    summary_names = [
        "packet_size",
        "header_size",
        "message_size",
        "ciphertext_size",
        "nonce_size",
        "pq_packet_size",
        "non_pq_packet_size",
    ]

    for summary_name in summary_names:
        summary = result[summary_name]
        row[f"{summary_name}_min"] = summary["min"]
        row[f"{summary_name}_max"] = summary["max"]
        row[f"{summary_name}_avg"] = summary["avg"]

    return row


def test_packet_size_by_interval():
    '''Measures and records packet-size overhead for each PQ interval.'''
    rows = []

    for interval in INTERVALS:
        result = run_packet_size_exchange(interval)
        row = flatten_result(result)
        print(f"PACKET SIZE INTERVAL: {interval}", row)
        assert result["messages"] == EXCHANGES * 2
        assert result["packet_size"]["min"] > 0
        rows.append(row)

    write_results(rows, RESULTS_FILE)


if __name__ == "__main__":
    test_packet_size_by_interval()