import threading
import time
from dataclasses import dataclass, asdict

from src.triple_ratchet.client.client_packets import build_ratchet_ack_packet, ratchet_update_id

ACK_TIMEOUT_SECONDS = 0.125
MAX_SEND_ATTEMPTS = 5

@dataclass
class PendingRatchetUpdate:
    '''
    Represents an outstanding asymmetric ratchet update waiting
    acknowledgement from the recipient.
    '''
    packet_bytes: bytes # Serialised packet for retransmission
    acknowledged: threading.Event # Set when the corresponding ACK is received.
    attempts: int = 0 # Number of transmission attempts made.
    last_sent_at: float = 0.0 # Timestamp of the most recent transmission.
    status: str = "pending" # Current update status (e.g. pending, awaiting, acknowledged).

@dataclass
class TransportMetrics:
    '''
    Stores performance metric collected during reliable transport
    evaluation.
    '''
    message_packets_sent: int = 0 #Total MESSAGE packets transmitted.
    ack_packets_sent: int = 0 # Total RATCHET_ACK packets transmitted.
    ratchet_update_retransmissions: int = 0 # Retransmissions of asymmetric ratchet updates.
    ack_timeouts: int = 0 # Ratchet updates that were not acknowledged.

class ReliableTransport:
    '''
    Manages reliable delivery of asymmetric ratchet updates.

    The transport layer performs retransmission for asymmetric ratchet
    transitions, processes acknowledgements, maintains pending update
    state, and enforces per-session ordering of outgoing messages.
    '''
    def __init__(self, server_sock, server_addr):
        # UDP socket used to communicate with the server.
        self.server_sock = server_sock
        self.server_addr = server_addr

        # State associated with reliable asymmetric ratchet updates.
        self.pending_updates = {}
        self.processed_updates = set()
        self.session_locks = {}

        # Synchronisation primitives for thread-safe access to shared state.
        self.pending_lock = threading.Lock()
        self.processed_lock = threading.Lock()
        self.session_lock = threading.Lock()

        # Performance metrics collected during transport evaluation.
        self.metrics = TransportMetrics()
        self.metrics_lock = threading.Lock()

    def _increment_metric(self, name, amount=1):
        with self.metrics_lock:
            current = getattr(self.metrics, name)
            setattr(self.metrics, name, current + amount)

    def get_metrics(self):
        with self.metrics_lock:
            return asdict(self.metrics)

    def reset_metrics(self):
        with self.metrics_lock:
            self.metrics = TransportMetrics()

    def get_session_lock(self, session_id):
        '''
        Returns the lock associated with the specified session, creating one if
        it doesn't already exist.
        '''
        with self.session_lock:
            lock = self.session_locks.get(session_id)

            if lock is None:
                lock = threading.Lock()
                self.session_locks[session_id] = lock

        return lock

    def send_unreliable(self, packet_bytes):
        '''
        Transmits a packet without acknowledgement or retransmission.

        Used for ordinary message packets that do not perform an asymmetric
        ratchet transition.
        '''
        self.server_sock.sendto(packet_bytes, self.server_addr)
        self._increment_metric("message_packets_sent")

    def _wait_and_retransmit(self, update_id, pending):
        '''
        Waits for an acknowledgement and retransmits the update following
        acknowledgement timeouts.
        '''
        # The initial transmission has already occurred.
        while pending.attempts < MAX_SEND_ATTEMPTS:
            if pending.acknowledged.wait(ACK_TIMEOUT_SECONDS):
                return

            self._send_pending_update(
                pending,
                is_retransmission=True,
            )

        if not pending.acknowledged.is_set():
            pending.status = "awaiting_ack"
            self._increment_metric("ack_timeouts")

    def _send_pending_update(self, pending, is_retransmission):
        '''
        Transmits a pending ratchet update packet to the server.
        '''
        pending.attempts += 1
        pending.last_sent_at = time.monotonic()

        self.server_sock.sendto(
            pending.packet_bytes,
            self.server_addr,
        )

        self._increment_metric("message_packets_sent")

        if is_retransmission:
            self._increment_metric("ratchet_update_retransmissions")

    def send_ratchet_update(self, packet, header):
        '''
        Reliably transmits an asymmetric ratchet update.

        The update is retransmitted until an acknowledgement is received or the
        maximum number of transmission attempts is reached. Pending updates are
        tracked to prevent duplicate transitions.
        '''
        update_id = ratchet_update_id(header)
        packet_bytes = packet.to_bytes()

        pending = PendingRatchetUpdate(
            packet_bytes=packet_bytes,
            acknowledged=threading.Event(),
        )

        with self.pending_lock:
            if update_id in self.pending_updates:
                return False

            self.pending_updates[update_id] = pending

        self._send_pending_update(pending, is_retransmission=False)
        retransmission_thread = threading.Thread(
            target=self._wait_and_retransmit,
            args=(update_id, pending),
            daemon=True,
        )
        retransmission_thread.start()

        return True

    def wait_for_update_ack(self, header, timeout=None):
        '''Waits for acknowledgement of a previously sent ratchet update.'''
        update_id = ratchet_update_id(header)

        with self.pending_lock:
            pending = self.pending_updates.get(update_id)

        # If it is no longer pending, handle_ack() has already removed it.
        if pending is None:
            return True

        return pending.acknowledged.wait(timeout)

    def handle_ack(self, ack_payload):
        '''
        Processes an incoming ratchet acknowledgement.

        If the acknowledgement corresponds to a pending asymmetric ratchet
        transition, the update is marked as acknowledged and removed from the
        pending update store.
        '''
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
        '''
        Determines whether an asymmetric ratchet update has already been
        processed.

        Used to detect retransmitted transition packets and prevent duplicate
        ratchet advancement.
        '''
        update_id = ratchet_update_id(header)

        with self.processed_lock:
            return update_id in self.processed_updates

    def mark_update_processed(self, header):
        '''
        Records a successfully processed asymmetric ratchet update.

        Processed updates are stored so that duplicate transition packets can be
        identified and acknowledged without advancing the ratchet state again.
        '''
        update_id = ratchet_update_id(header)

        with self.processed_lock:
            self.processed_updates.add(update_id)

    def has_pending_update(self, session_id):
        '''
        Checks whether a session has a pending ratchet update awaiting
        acknowledgement.
        '''
        with self.pending_lock:
            return any(
                update_id[0] == session_id
                for update_id in self.pending_updates
            )

    def send_ratchet_ack(self, sender, recipient, header):
        '''
        Constructs and transmits an acknowledgement for an asymmetric ratchet
        update.

        The acknowledgement informs the sender that the corresponding ratchet
        transition has been successfully processed.
        '''
        ack_packet = build_ratchet_ack_packet(sender, recipient, header)

        self.server_sock.sendto(ack_packet.to_bytes(), self.server_addr)
        self._increment_metric("ack_packets_sent")

    def send_message_packet(self, packet, header):
        '''
        Transmits an outgoing message packet.

        Ordinary messages are transmitted once using UDP, while packets
        containing asymmetric ratchet updates are sent using the reliable
        transport mechanism. Per-session locking prevents concurrent asymmetric
        transitions from being transmitted.
        '''
        session_id = header["session_id"]
        is_ratchet_update = header.get("is_ratchet_update", False)
        session_lock = self.get_session_lock(session_id)


        with session_lock:
            if is_ratchet_update:
                if self.has_pending_update(session_id):
                    raise RuntimeError(
                        "Cannot send another asymmetric ratchet update while "
                        "a previous transition is awaiting acknowledgement"
                    )

                return self.send_ratchet_update(packet, header)

            self.send_unreliable(packet.to_bytes())
            return True