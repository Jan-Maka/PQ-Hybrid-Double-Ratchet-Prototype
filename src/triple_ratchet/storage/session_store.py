import uuid
import os

class SessionStore:
    def __init__(self):
        self.sessions = {}

    def find_session(self, user1, user2):
        for session_id, session in self.sessions.items():
            if set(session["users"]) == {user1, user2}:
                return session_id
        return None

    def create_session(self, user1, user2):
        session_id = str(uuid.uuid4())
        root_key = os.urandom(32).hex()
        self.sessions[session_id] = {
            "users": set([user1, user2]),
            "root_key": root_key,
            "messages": []
        }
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
        return self.sessions[session_id]["root_key"]
