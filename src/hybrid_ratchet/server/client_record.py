from dataclasses import dataclass, field

@dataclass
class ClientRecord:
    '''
    Stores the server-side information associated with a registered client.

    Each record contains the client's identity, network address, active
    session identifier, and the public prekeys required to establish new
    secure communication sessions.
    '''

    username: str
    address: tuple[str, int] | None
    active_session: str | None
    dh_prekey: str
    pq_prekey: str