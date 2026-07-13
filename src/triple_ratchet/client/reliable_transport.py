import threading
import time
from dataclasses import dataclass

from src.triple_ratchet.client.client_packets import build_ratchet_ack_packet, ratchet_update_id

ACK_TIMEOUT_SECONDS = 0.125
MAX_SEND_ATTEMPTS = 5

@dataclass
class PendingRatchetUpdate:
    packet_bytes: bytes
    acknowledged: threading.Event
    attempts: int = 0
    last_sent_at: float = 0.0
    status: str = "pending"

class ReliableTransport:
    def __init__(self, server_sock, server_addr):
        self.server_sock = server_sock
        self.server_addr = server_addr

        self.pending_updates = {}
        self.processed_updates = set()
        self.session_locks = {}

        self.pending_lock = threading.Lock()
        self.processed_lock = threading.Lock()
        self.session_lock = threading.Lock()

    def get_session_lock(self, session_id):
        with self.session_lock:
            lock = self.session_locks.get(session_id)

            if lock is None:
                lock = threading.Lock()
                self.session_locks[session_id] = lock

        return lock

    def send_unreliable(self, packet_bytes):
        self.server_sock.sendto(packet_bytes, self.server_addr)

    def send_ratchet_update(self, packet, header):
        update_id = ratchet_update_id(header)

        packet_bytes = packet.to_bytes()

        pending = PendingRatchetUpdate(
            packet_bytes=packet_bytes,
            acknowledged=threading.Event(),
        )

        with self.pending_lock:
            existing = self.pending_updates.get(update_id)

            if existing is not None:
                pending = existing
            else:
                self.pending_updates[update_id] = pending


        for attempt in range(MAX_SEND_ATTEMPTS):
            pending.attempts += 1
            pending.last_sent_at = time.monotonic()

            self.server_sock.sendto(pending.packet_bytes, self.server_addr)

            if pending.acknowledged.wait(ACK_TIMEOUT_SECONDS):
                with self.pending_lock:
                    self.pending_updates.pop(update_id, None)

                return True

        pending.status = "awaiting_ack"
        return False


    def handle_ack(self, ack_payload):
        update_id = ratchet_update_id(ack_payload)

        with self.pending_lock:
            pending = self.pending_updates.get(update_id)

        if pending is None:
            return False

        pending.acknowledged.set()
        pending.status = "acknowledged"
        self.pending_updates.pop(update_id, None)
        return True

    def was_update_processed(self, header):
        update_id = ratchet_update_id(header)

        with self.processed_lock:
            return update_id in self.processed_updates

    def mark_update_processed(self, header):
        update_id = ratchet_update_id(header)

        with self.processed_lock:
            self.processed_updates.add(update_id)

    def send_ratchet_ack(self, sender, recipient, header):
        ack_packet = build_ratchet_ack_packet(sender, recipient, header)

        self.server_sock.sendto(ack_packet.to_bytes(), self.server_addr)

    def send_message_packet(self, packet, header):
        session_id = header["session_id"]

        session_lock = self.get_session_lock(session_id)

        with session_lock:
            if header.get("is_ratchet_update", False):
                self.send_ratchet_update(packet, header)
            else:
                self.send_unreliable(packet.to_bytes())