import queue
import socket
import threading

from src.triple_ratchet.client.reliable_transport import ReliableTransport
from src.triple_ratchet.protocol.packet import Packet
from src.triple_ratchet.benchmarks.helpers.ratchet_helper import send_test_message, receive_test_message

MESSAGE_WAIT_SECONDS = 1.0
SESSION_ID = "test-session"
ACK_TIMEOUT_SECONDS = 0.125
MAX_SEND_ATTEMPTS = 5

class ReliableTestEndpoint:
    '''
    Represents a reliable messaging endpoint used during reliable transport benchmarks.

    The endpoint combines a ratchet state, UDP socket, and reliable transport
    layer. It asynchronously receives encrypted messages and acknowledgements,
    performs ratchet decryption, handles duplicate ratchet updates, and records
    transport and decryption metrics.
    '''
    def __init__(self, username, peer_username, sock, server_addr, ratchet_store):
        self.username = username
        self.peer_username = peer_username
        self.sock = sock
        self.sock.settimeout(0.05)
        self.ratchet_store = ratchet_store
        self.transport = ReliableTransport(self.sock, server_addr)
        self.inbox = queue.Queue()
        self.stop_event = threading.Event()
        self.listener_thread = threading.Thread(
            target=self.receive_loop,
            daemon=True,
        )
        self.metrics_lock = threading.Lock()

        self.message_datagrams_received = 0
        self.ack_datagrams_received = 0

        self.decrypt_failures = 0
        self.successful_decryptions = 0
        self.plaintext_mismatches = 0
        self.listener_errors = 0
        self.duplicate_updates = 0
        self.acks_processed = 0

    def start(self):
        '''Starts background packet-receiving thread.'''
        self.listener_thread.start()

    def stop(self):
        '''Stops background packet-receiving thread.'''
        self.stop_event.set()
        self.listener_thread.join(timeout=1)

    def receive_loop(self):
        '''
         Receives and processes messages and ratchet acknowledgements.

        The loop decrypts valid messages, acknowledges ratchet updates, ignores
        duplicate updates, and records delivery and processing metrics.

        :return:
        '''
        while not self.stop_event.is_set():
            try:
                data, _ = self.sock.recvfrom(65535)
            except socket.timeout:
                continue
            except OSError:
                break
            try:
                packet = Packet.from_bytes(data)

                # Process acknowledgements used by the reliable transport layer.
                if packet.packet_type == "RATCHET_ACK":
                    with self.metrics_lock:
                        self.ack_datagrams_received += 1

                    if self.transport.handle_ack(packet.payload):
                        with self.metrics_lock:
                            self.acks_processed += 1

                        continue
                if packet.packet_type != "MESSAGE":
                    continue

                with self.metrics_lock:
                    self.message_datagrams_received += 1

                header = packet.payload["header"]
                is_update = header.get("is_ratchet_update", False)

                # Ignore duplicate ratchet updates whilst still acknowledging them
                # so retransmissions can terminate correctly.
                if is_update and self.transport.was_update_processed(header):
                    with self.metrics_lock:
                        self.duplicate_updates += 1
                    self.transport.send_ratchet_ack(self.username, packet.sender, header)
                    continue

                # Attempt to decrypt the received message using the ratchet state.
                try:
                    plaintext = receive_test_message(self.ratchet_store, packet)
                except Exception:
                    with self.metrics_lock:
                        self.decrypt_failures += 1
                    continue

                # Record successful ratchet updates before acknowledging them.
                if is_update:
                    self.transport.mark_update_processed(header)
                    self.transport.send_ratchet_ack(self.username, packet.sender, header)
                with self.metrics_lock:
                    self.successful_decryptions += 1
                self.inbox.put(plaintext)

            except Exception:
                with self.metrics_lock:
                    self.listener_errors += 1

    def send_message(self, plaintext):
        '''
        Encrypts and reliably transmits a message to the peer endpoint.

        Ratchet update message require an acknowledgement before the operation
        is considered successful.

        :param plaintext:
        :raises TimeoutError: If a ratchet update cannot be registered or acknowledged.
        :return: True when the message has been transmitted successfully.
        '''
        packet = send_test_message(
            self.ratchet_store,
            SESSION_ID,
            self.username,
            self.peer_username,
            plaintext,
        )
        header = packet.payload["header"]

        sent = self.transport.send_message_packet(packet, header)

        if not sent:
            raise TimeoutError(
                "Ratchet update could not be registered for transmission"
            )

        # Ratchet update messages require an explicit acknowledgement to ensure
        # both endpoints remain synchronised before subsequent messages are sent.
        if header.get("is_ratchet_update", False):
            acknowledged = self.transport.wait_for_update_ack(
                header,
                timeout=(
                        ACK_TIMEOUT_SECONDS * MAX_SEND_ATTEMPTS
                        + 0.5
                ),
            )

            if not acknowledged:
                raise TimeoutError(
                    "Ratchet update acknowledgement timed out"
                )

        return True

    def wait_for_message(self, expected_plaintext):
        '''
        Waits for and validates the next decrypted message.

        :param expected_plaintext:
        :return: True if the received plaintext matches the expected value
        otherwise False.
        '''
        try:
            plaintext = self.inbox.get(timeout=MESSAGE_WAIT_SECONDS)
        except queue.Empty:
            return False

        if plaintext != expected_plaintext:
            with self.metrics_lock:
                self.plaintext_mismatches += 1
            return False

        return True