import random
import socket
import threading
import time

from src.hybrid_ratchet.protocol.packet import Packet

HOST = "127.0.0.1"
BUFFSIZE = 65535

def create_test_socket():
    '''Creates and configures a UDP socket for use in network benchmarks.'''
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind((HOST, 0))
    sock.settimeout(5.0)
    return sock

def initialise_test_network():
    '''Creates the server, Alice, and Bob sockets used by a test network.'''
    server_sock = create_test_socket()
    alice_sock = create_test_socket()
    bob_sock = create_test_socket()

    return {
        "server_sock": server_sock,
        "server_addr": server_sock.getsockname(),

        "alice_sock": alice_sock,
        "alice_addr": alice_sock.getsockname(),

        "bob_sock": bob_sock,
        "bob_addr": bob_sock.getsockname(),
    }

def run_test_server(server_sock, clients, stop_event):
    '''Relays UDP packets between clients without introducing impairments.'''
    while not stop_event.is_set():
        try:
            data, _ = server_sock.recvfrom(BUFFSIZE)
        except socket.timeout:
            continue
        except OSError:
            break

        packet = Packet.from_bytes(data)
        recipient_addr = clients.get(packet.recipient)

        if recipient_addr is not None:
            try:
                server_sock.sendto(data, recipient_addr)
            except OSError:
                break

def run_impaired_server(server_sock, clients, profile, stop_event):
    '''Relays packets whilst applying the configured loss and jitter profile.'''
    loss_rate = profile.get("loss_rate", 0.0)
    max_jitter_ms = profile.get("max_jitter_ms", 0)
    jitter_seconds = max_jitter_ms / 1000

    while not stop_event.is_set():
        try:
            data, _ = server_sock.recvfrom(BUFFSIZE)
        except socket.timeout:
            continue
        except OSError:
            break

        if not data:
            continue

        try:
            packet = Packet.from_bytes(data)
        except Exception:
            continue

        recipient_addr = clients.get(packet.recipient)
        if recipient_addr is None:
            continue

        if random.random() < loss_rate:
            continue

        if jitter_seconds > 0:
            time.sleep(random.uniform(0, jitter_seconds))

        try:
            server_sock.sendto(data, recipient_addr)
        except OSError:
            break

def _flush_reversed_window(server_sock, window):
    '''Forwards all buffered packets in reverse arrival order.'''
    for data, recipient_addr in reversed(window):
        server_sock.sendto(data, recipient_addr)
    window.clear()

def run_window_reordering_server(server_sock, clients, window_size, stop_event):
    '''Relays packets in reversed windows to simulate out-of-order delivery.'''
    if window_size < 1:
        raise ValueError("window_size must be at least 1")

    window = []

    while not stop_event.is_set():
        try:
            data, _ = server_sock.recvfrom(BUFFSIZE)
        except socket.timeout:
            continue
        except OSError:
            break

        if not data:
            continue

        try:
            packet = Packet.from_bytes(data)
        except Exception:
            continue

        recipient_addr = clients.get(packet.recipient)

        if recipient_addr is None:
            continue

        window.append((data, recipient_addr))

        if len(window) >= window_size:
            try:
                _flush_reversed_window(server_sock, window)
            except OSError:
                break

def start_test_network():
    '''Starts a standard packet-relay network for benchmarks.'''
    network = initialise_test_network()

    clients = {
        "alice": network["alice_addr"],
        "bob": network["bob_addr"],
    }

    stop_event = threading.Event()

    server_thread = threading.Thread(target=run_test_server, args=(network["server_sock"], clients, stop_event), daemon=True)
    server_thread.start()

    network["stop_event"] = stop_event
    network["server_thread"] = server_thread

    return network

def start_resilience_network(profile):
    '''Starts a test network using the specified impairment profile.'''
    network = initialise_test_network()

    clients = {
        "alice": network["alice_addr"],
        "bob": network["bob_addr"],
    }

    stop_event = threading.Event()

    server_thread = threading.Thread(target=run_impaired_server, args=(network["server_sock"], clients, profile ,stop_event),
                                     daemon=True)
    server_thread.start()

    network["stop_event"] = stop_event
    network["server_thread"] = server_thread

    return network

def start_out_of_order_network(window_size):
    '''Starts a test network that delivers packets in reversed windows.'''
    network = initialise_test_network()

    clients = {
        "alice": network["alice_addr"],
        "bob": network["bob_addr"],
    }

    stop_event = threading.Event()

    server_thread = threading.Thread(target=run_window_reordering_server, args=(network["server_sock"], clients, window_size,stop_event),
                                     daemon=True)
    server_thread.start()

    network["stop_event"] = stop_event
    network["server_thread"] = server_thread

    return network

def stop_test_network(network):
    '''Stops the test server and closes all associated sockets.'''
    network["stop_event"].set()
    network["server_thread"].join(timeout=1)

    network["alice_sock"].close()
    network["bob_sock"].close()
    network["server_sock"].close()

