import json

class Packet:
    '''
    Represents a protocol packet exchanged between clients and the server.

    Each packet contains a packet type together with optional sender,
    recipient, payload, and session information. Packets are serialised
    to JSON before transmission and reconstructed on receipt.
    '''
    def __init__(self, packet_type, sender=None, recipient=None, payload=None, session_id=None):
        '''Creates a new protocol packet.'''
        self.packet_type = packet_type
        self.sender = sender
        self.recipient = recipient
        self.payload = payload or {}
        self.session_id = session_id

    def to_bytes(self):
        '''Serialises the packet into a JSON-encoded byte sequence.'''
        packet_dict = {
            "type": self.packet_type,
            "sender": self.sender,
            "recipient": self.recipient,
            "payload": self.payload,
            "session_id": self.session_id,
        }
        return json.dumps(packet_dict).encode()

    @staticmethod
    def from_bytes(data: bytes):
        '''Reconstructs a Packet from a JSON-encoded byte sequence.'''

        # Decode the received JSON packet.
        packet_dict = json.loads(data.decode())
        return Packet(
            packet_dict["type"],
            packet_dict["sender"],
            packet_dict["recipient"],
            packet_dict["payload"],
            packet_dict["session_id"],
        )
