# PQ-Hybrid-Ratchet-Prototype
This project implements a prototype of a hybrid post-quantum secure messaging protocol based on the Double Ratchet architecture. The protocol combines the Signal Double Ratchet with periodic post-quantum key updates using ML-KEM to provide resilience against both classical and quantum adversaries. The prototype includes a client-server messaging application and a benchmarking framework used to evaluate computational performance, network resilience, latency, packet size, and message delivery under unreliable network conditions.
## Requirements

---

### Software
- Python version 3.10
### Python Libraries
Install the required Python packages using:
```bash
pip install cryptography libqos-python psutil
```
The prototype depends on the following Python packages:
- ``cryptogrpahy``(v48.0.0)
- ``libqos-python``(v0.15.0)
- ``oqs``(v0.10.2)
- ``psutil``(v7.2.2)

#### Official Resources:
- **Cryptography** – https://cryptography.io/
- **liboqs-python** – https://github.com/open-quantum-safe/liboqs-python
- **Open Quantum Safe** (liboqs) – https://openquantumsafe.org/
- **psutil** – https://psutil.readthedocs.io/

## Running the Prototype

---
To start the messaging server, execute:
```bash
python3 run_server.py
```

Once the server is running, launch one or more client instances in seperate terminals:
```bash
python3 run_client.py
```

Each client automatically connects to the server running on `localhost` and prompts the user to enter a username. After connecting, users can establish secure messaging sessions and exchange encrypted messages with other connected clients.

## Running Benchmark Suite

---
The prototype includes a benchmarking framework for evaluating the performance and reliability of the Hybrid Ratchet protocol implementation.

To launch the benchmark suite, execute:
```bash
python3 run_benchmark.py
```
A menu will be displayed allowing the desired benchmark to be selected.

The available benchmarks are:

- **Computational Cost** – Measures the computational overhead of the protocol under different post-quantum update intervals.
- **Packet Size** – Measures the size of transmitted protocol messages.
- **Round-Trip Time (RTT)** – Measures message latency using the standard UDP transport.
- **Reliable Round-Trip Time (Reliable RTT)** – Measures message latency when the reliable transport mechanism is enabled.
- **Network Resilience** – Evaluates protocol performance under packet loss and network jitter using the standard UDP transport.
- **Reliable Network Resilience** – Evaluates protocol performance under packet loss and network jitter using the reliable transport implementation.
- **Out-of-Order Delivery** – Evaluates protocol behaviour when messages arrive out of order.

The results of each benchmark are automatically exported as CSV files and stored in:

[src/triple_ratchet/benchmarks/test-results/](src/triple_ratchet/benchmarks/test-results/)

These files contain the recorded benchmark measurements and can be used for further analysis or to regenerate the figures presented in the accompanying dissertation.

## Protocol Logging

---
The prototype provides configurable protocol tracing to support debugging, demonstration, and protocol verification.

Logging can be enabled independently for different protocol components using the following configuration flags:

* `TRACE_ASYM_MESSAGES` – Logs asymmetric ratchet operations, including Diffie–Hellman and post-quantum key updates.
* `TRACE_SYM_MESSAGES` – Logs symmetric ratchet operations during message encryption and decryption.
* `TRACE_SKIPPED_MESSAGES` – Logs message gaps, skipped message keys, and the processing of out-of-order messages.
* `TRACE_SESSION_CONFIG` – Logs session establishment and protocol configuration information.

The `LOG_SUMMARY` flag controls the level of detail produced by the enabled logging categories:

* When set to `True`, concise summaries of protocol events are displayed.
* When set to `False`, detailed internal protocol state is displayed, including cryptographic values used during ratchet operations.

For example:

```python
LOG_SUMMARY = True

TRACE_ASYM_MESSAGES = True
TRACE_SYM_MESSAGES = False
TRACE_SKIPPED_MESSAGES = True
TRACE_SESSION_CONFIG = False
```

This configuration displays concise logs for asymmetric ratchet operations and skipped-message processing while suppressing the remaining logging categories.

Logging configuration does not alter the operation of the protocol. Detailed logging should only be enabled for testing and demonstration because it may expose sensitive cryptographic state.
