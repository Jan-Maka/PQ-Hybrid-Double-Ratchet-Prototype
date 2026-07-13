from dataclasses import dataclass, field

@dataclass
class SessionRecord:
    session_id: str
    users: tuple[str,str]
    root_key: str
    pending_messages: dict = field(default_factory=dict)
    pending_acks: dict = field(default_factory=dict)