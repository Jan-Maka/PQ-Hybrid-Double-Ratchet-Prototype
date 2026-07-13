from src.triple_ratchet.server.client_record import ClientRecord


class ClientStore:
    def __init__(self):
        self.clients = {}

    def add_client(self, username, dh_prekey, pq_prekey):
        if username in self.clients:
            return False

        self.clients[username] = ClientRecord(
            username=username,
            address=None,
            active_session=None,
            dh_prekey=dh_prekey,
            pq_prekey=pq_prekey,
        )
        return True

    def get_client(self, username):
        if self.client_exists(username):
            return self.clients[username]
        return None

    def client_exists(self, username):
        return username in self.clients

    def login_client(self, username, address):
        client = self.get_client(username)

        if client is None:
            return False

        client.address = address
        return True

    def logout_client(self, username):
        client = self.get_client(username)

        if client is None:
            return False

        client.address = None
        client.active_session = None
        return True

    def is_online_client(self, username):
        client = self.get_client(username)

        if client is None:
            return False

        return client.address is not None

    def get_address(self, username):
        client = self.get_client(username)

        if client is None:
            return None

        return client.address

    def set_active_session(self, username, session_id):
        client = self.get_client(username)

        if client is None:
            return False

        if client.address is None:
            return False

        client.active_session = session_id
        return True

    def get_active_session(self, username):
        client = self.get_client(username)

        if client is None:
            return None

        return client.active_session

    def clear_active_session(self, username):
        client = self.get_client(username)

        if client is None:
            return False

        client.active_session = None
        return True

    def get_client_prekeys(self, username):
        client = self.get_client(username)

        if client is None:
            return None

        return {
            "dh_prekey": client.dh_prekey,
            "pq_prekey": client.pq_prekey,
        }
