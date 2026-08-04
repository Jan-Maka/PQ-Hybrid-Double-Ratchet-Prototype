from src.hybrid_ratchet.benchmarks.size_benchmark import test_packet_size_by_interval as packet_size
from src.hybrid_ratchet.benchmarks.comp_benchmark import test_ratchet_variants as comp_benchmark
from src.hybrid_ratchet.benchmarks.rtt_benchmark import test_rtt_ratchet_benchmark as rtt_benchmark
from src.hybrid_ratchet.benchmarks.reliable_rtt_benchmark import test_reliable_rtt_benchmark as reliable_rtt_benchmark
from src.hybrid_ratchet.benchmarks.resilience_benchmark import test_network_resilience_behaviour as network_resilience_behaviour
from src.hybrid_ratchet.benchmarks.reliable_resilience_benchmark import test_reliable_network_resilience as reliable_resilience_behaviour
from src.hybrid_ratchet.benchmarks.network_out_of_order_benchmark import test_window_out_of_order_delivery as network_out_of_order_delivery

def main():
    print("\n========== Hybrid Ratchet Benchmark Suite ==========")
    print("1. Packet Size")
    print("2. Computational Cost")
    print("3. Round-Trip Time")
    print("4. Reliable Round-Trip Time")
    print("5. Network Resilience")
    print("6. Reliable Network Resilience")
    print("7. Out-of-Order Delivery")
    print("0. Exit")

    choice = input("Select benchmark: ")

    match choice:
        case "1":
            packet_size()
        case "2":
            comp_benchmark()
        case "3":
            rtt_benchmark()
        case "4":
            reliable_rtt_benchmark()
        case "5":
            network_resilience_behaviour()
        case "6":
            reliable_resilience_behaviour()
        case "7":
            network_out_of_order_delivery()
        case "0":
            exit(0)
        case _:
            exit(1)

if __name__ == "__main__":
    main()