from dataclasses import dataclass, field

@dataclass
class SessionRecord:
    '''
    Stores the server-side state associated with an active communication
    session.

    Each record maintains the session identifier, participating users, the
    initial root key established during the handshake, and any messages or
    acknowledgements awaiting delivery.
    '''

    session_id: str
    users: tuple[str,str]
    root_key: str

    pending_messages: dict = field(default_factory=dict)
    pending_acks: dict = field(default_factory=dict)