import uuid
import os

from src.triple_ratchet.server.session_record import SessionRecord


class SessionStore:
    '''
    Manages active communication sessions maintained by the server.

    The store is responsible for creating and retrieving sessions,
    maintaining session state, and managing messages or acknowledgements
    awaiting delivery.
    '''

    def __init__(self):
        self.sessions = {}

    def find_session(self, user1, user2):
        '''Returns the session shared between two users, if one exists.'''
        for session_id, session in self.sessions.items():
            if {user1, user2} == set(session.users):
                return session_id
        return None

    def create_session(self, user1, user2):
        '''
        Creates a new communication session between two users and generates an
        initial root key.
        '''
        session_id = str(uuid.uuid4())
        root_key = os.urandom(32).hex()
        self.sessions[session_id] = SessionRecord(
            session_id,
            (user1,user2),
            root_key
        )
        return session_id

    def get_or_create_session(self,user1, user2):
        '''
        Returns an existing session between two users or a new one if
        required.
        '''
        session_id = self.find_session(user1, user2)
        if session_id is not None:
            return session_id, False

        session_id = self.create_session(user1, user2)
        return session_id, True

    def session_exists(self, session_id):
        '''Checks whether the specified session exists.'''
        return session_id in self.sessions

    def get_session(self, session_id):
        '''Returns the session assocaited with the specified session_id.'''
        return self.sessions[session_id]

    def get_session_key(self, session_id):
        '''Returns the root key associated with the specified session_id.'''
        return self.sessions[session_id].root_key

    def add_pending_message(self, session_id, recipient, message_id ,packet):
        '''Queues a message for later delivery to the specified recipient.'''
        session = self.get_session(session_id)

        recipient_messages = session.pending_messages.setdefault(
            recipient,
            {},
        )

        if message_id in recipient_messages:
            return False

        recipient_messages[message_id] = packet
        return True


    def get_pending_messages(self, session_id, recipient):
        '''Returns any queued messages for the specified recipient.'''
        session = self.get_session(session_id)

        recipient_messages = session.pending_messages.get(
            recipient,
            {},
        )

        return list(recipient_messages.values())

    def clear_pending_messages(self, session_id, recipient):
        '''Removes all queued messages for the specified recipient.'''
        session = self.get_session(session_id)
        session.pending_messages.pop(recipient, None)

    def add_pending_ack(self, session_id, recipient, packet):
        '''Stores a pending ratchet acknowledgement for the specified recipient.'''
        session = self.get_session(session_id)
        if recipient not in session.pending_acks:
            raise ValueError(f"Recipient {recipient} not found in session")
        session.pending_acks[recipient] = packet

    def get_pending_ack(self, session_id, recipient):
        '''Returns a pending ratchet acknowledgement for the specified recipient.'''
        session = self.get_session(session_id)
        return session.pending_acks.get(recipient)

    def clear_pending_ack(self, session_id, recipient):
        '''Clears any stored ratchet acknowledgement for the specified recipient.'''
        session = self.get_session(session_id)
        session.pending_acks[recipient] = None

