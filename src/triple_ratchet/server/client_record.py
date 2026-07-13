from dataclasses import dataclass, field

@dataclass
class ClientRecord:
    username: str
    address: tuple[str, int] | None
    active_session: str | None
    dh_prekey: str
    pq_prekey: str