from src.triple_ratchet.server.client_record import ClientRecord


class ClientStore:
    '''
    Manages the collection of registered clients maintained by the server.

    The store is responsible for client registration, login status, active
    session tracking, network addresses, and retrieval of public prekeys
    required for session establishment.
    '''
    def __init__(self):
        self.clients = {}

    def add_client(self, username, dh_prekey, pq_prekey):
        '''
        Registers a new client with its public prekeys.

        :param username:
        :param dh_prekey:
        :param pq_prekey:
        :return: True if the client was successfully registered, otherwise False
        if a user already exists.
        '''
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
        '''Returns the client record for the specified username.'''
        if self.client_exists(username):
            return self.clients[username]
        return None

    def client_exists(self, username):
        '''Checks whether a client is registered.'''
        return username in self.clients

    def login_client(self, username, address):
        '''Marks a client as online by recording its network address.'''
        client = self.get_client(username)

        if client is None:
            return False

        client.address = address
        return True

    def logout_client(self, username):
        '''Logs a client out and clears any active session information.'''
        client = self.get_client(username)

        if client is None:
            return False

        client.address = None
        client.active_session = None
        return True

    def is_online_client(self, username):
        '''Returns whether the specified client is currently online.'''
        client = self.get_client(username)

        if client is None:
            return False

        return client.address is not None

    def get_address(self, username):
        '''Returns the network address of the specified client.'''
        client = self.get_client(username)

        if client is None:
            return None

        return client.address

    def set_active_session(self, username, session_id):
        '''Associates an active communication session with a client.'''
        client = self.get_client(username)

        if client is None:
            return False

        if client.address is None:
            return False

        client.active_session = session_id
        return True

    def get_active_session(self, username):
        '''Returns the identifier of the client's active session.'''
        client = self.get_client(username)

        if client is None:
            return None

        return client.active_session

    def clear_active_session(self, username):
        '''Removes the active session associated with a client.'''
        client = self.get_client(username)

        if client is None:
            return False

        client.active_session = None
        return True

    def get_client_prekeys(self, username):
        '''Returns the client's public prekeys used for session establishment.'''
        client = self.get_client(username)

        if client is None:
            return None

        return {
            "dh_prekey": client.dh_prekey,
            "pq_prekey": client.pq_prekey,
        }
