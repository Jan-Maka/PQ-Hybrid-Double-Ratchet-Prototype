
class ClientStore:
    def __init__(self):
        self.clients = {}

    def add_client(self, username, dh_prekey, pq_prekey):
        if username in self.clients:
            return False

        self.clients[username] = {
            "address": None,
            "active_session":None,
            "dh_prekey":dh_prekey,
            "pq_prekey":pq_prekey,
        }
        return True

    def get_client(self, username):
        if self.client_exists(username):
            return self.clients[username]
        return None

    def client_exists(self, username):
        return username in self.clients

    def login_client(self, username, address):
        if self.client_exists(username):
            self.clients[username]["address"] = address
            return True
        return False

    def logout_client(self, username):
        if not self.client_exists(username):
            return False
        self.clients[username]["address"] = None
        return True

    def is_online_client(self, username):
        return self.clients[username]["address"] is not None

    def get_address(self, username):
        if self.client_exists(username) and self.is_online_client(username):
            return self.clients[username]["address"]
        return None

    def set_active_session(self, username, session_id):
        if self.client_exists(username) and self.is_online_client(username):
            self.clients[username]["active_session"] = session_id

    def get_active_session(self, username):
        if self.client_exists(username) and self.is_online_client(username):
            return self.clients[username]["active_session"]
        return None

    def clear_active_session(self, username):
        if self.client_exists(username):
            self.clients[username]["active_session"] = None

    def get_client_prekeys(self, username):
        client = self.get_client(username)
        return {
            "dh_prekey": client["dh_prekey"],
            "pq_prekey": client["pq_prekey"],
        }
