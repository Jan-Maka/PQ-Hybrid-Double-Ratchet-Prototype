# PQ-Signal-Hybrid-Double-Ratchet-Prototype
This project implements a prototype of a hybrid post-quantum secure messaging protocol based on the Double Ratchet architecture. The protocol combines the Signal Double Ratchet with periodic post-quantum key updates using ML-KEM to provide resilience against both classical and quantum adversaries. The prototype includes a client-server messaging application and a benchmarking framework used to evaluate computational performance, network resilience, latency, packet size, and message delivery under unreliable network conditions.
## Requirements

### Software


- Python 3.10
- CMake (required to build `liboqs`)
- C/C++ compiler (required to build `liboqs`)
- Git (required when cloning `liboqs` from its official repository)

> **Note** `liboqs` is a native C library and must be compiled before use. Refer to the official `liboqs` installation guide for platform-specific build instructions.

### Install Python dependencies

```bash
pip install cryptography psutil prompt_toolkit matplotlib pandas
```

`matplotlib` and `pandas` are required only for the benchmark analysis and figure generation scripts contained in the `analysis/` directory.

### Install liboqs-python

Follow the installation instructions for liboqs-python:

https://github.com/open-quantum-safe/liboqs-python

### Official Resources

- **Cryptography** – https://cryptography.io/
- **liboqs-python** – https://github.com/open-quantum-safe/liboqs-python
- **Open Quantum Safe (liboqs)** – https://openquantumsafe.org/
- **psutil** – https://psutil.readthedocs.io/
- **prompt_toolkit** – https://python-prompt-toolkit.readthedocs.io/
- **matplotlib** – https://matplotlib.org/
- **pandas** – https://pandas.pydata.org/

### Running the Prototype

Open a terminal and navigate to the project's root directory:

```bash
cd /path/to/PQ-Hybrid-Double-Ratchet-Prototype
```

Start the messaging server:

```bash
python3 -m src.hybrid_ratchet.run_server
```

Open one or more additional terminals, navigate to the same project root directory, and start a client in each terminal:

```bash
cd /path/to/PQ-Hybrid-Double-Ratchet-Prototype
python3 -m src.hybrid_ratchet.run_client
```

Running the scripts as Python modules ensures that the `src.triple_ratchet` package is resolved correctly and that all internal imports function as expected.

Each client automatically connects to the server running on `localhost` and prompts the user to enter a username. After connecting, users can establish secure messaging sessions and exchange encrypted messages with other connected clients.

Each client automatically connects to the server running on `localhost` and prompts the user to enter a username. After connecting, users can establish secure messaging sessions and exchange encrypted messages with other connected clients.

## Running the Benchmark Suite

The prototype includes a benchmarking framework for evaluating the performance and reliability of the Hybrid Ratchet protocol implementation.

Open a terminal, navigate to the project's root directory, and launch the benchmark suite:

```bash
cd /path/to/PQ-Hybrid-Double-Ratchet-Prototype
python3 -m src.hybrid_ratchet.run_benchmark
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

Benchmark results are automatically exported as CSV files and stored in:

```text
src/hybrid_ratchet/benchmarks/analysis/csv-results
```

The `analysis/` directory also contains the scripts used to generate the graphs presented in the accompanying dissertation. Together, the raw CSV files and analysis scripts enable the reported experimental results and figures to be reproduced.
## Protocol Logging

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
