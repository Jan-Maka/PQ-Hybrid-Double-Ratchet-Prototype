
class ClientStore:
    def __init__(self):
        self.clients = {}

    def add_client(self, username):
        if username in self.clients:
            return False

        self.clients[username] = {
            "address": None
        }
        return True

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