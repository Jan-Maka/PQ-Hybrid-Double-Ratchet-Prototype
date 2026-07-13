import uuid
import os

from src.triple_ratchet.server.session_record import SessionRecord


class SessionStore:
    def __init__(self):
        self.sessions = {}

    def find_session(self, user1, user2):
        for session_id, session in self.sessions.items():
            if {user1, user2} == set(session.users):
                return session_id
        return None

    def create_session(self, user1, user2):
        session_id = str(uuid.uuid4())
        root_key = os.urandom(32).hex()
        self.sessions[session_id] = SessionRecord(
            session_id,
            (user1,user2),
            root_key
        )
        return session_id

    def get_or_create_session(self,user1, user2):
        session_id = self.find_session(user1, user2)
        if session_id is not None:
            return session_id, False

        session_id = self.create_session(user1, user2)
        return session_id, True

    def session_exists(self, session_id):
        return session_id in self.sessions

    def get_session(self, session_id):
        return self.sessions[session_id]

    def get_session_key(self, session_id):
        return self.sessions[session_id].root_key

    def add_pending_message(self, session_id, recipient, packet):
        session = self.get_session(session_id)
        if recipient not in session.pending_messages:
            session.pending_messages[recipient] = []
        session.pending_messages[recipient].append(packet)

    def get_pending_messages(self, session_id, recipient):
        session = self.get_session(session_id)
        return session.pending_messages.get(recipient, [])

    def clear_pending_messages(self, session_id, recipient):
        session = self.get_session(session_id)
        session.pending_messages[recipient] = []

    def add_pending_ack(self, session_id, recipient, packet):
        session = self.get_session(session_id)
        if recipient not in session.pending_acks:
            raise ValueError(f"Recipient {recipient} not found in session")
        session.pending_acks[recipient] = packet

    def get_pending_ack(self, session_id, recipient):
        session = self.get_session(session_id)
        return session.pending_acks.get(recipient)

    def clear_pending_ack(self, session_id, recipient):
        session = self.get_session(session_id)
        session.pending_acks[recipient] = None

