from dataclasses import dataclass, field


@dataclass
class RatchetState:
    RK: str
    CK_send: str | None = None
    CK_recv: str | None = None
    sk_r : str | None = None
    pk_r : str | None = None
    remote_pk_r: str | None = None
    pq_pk: str | None = None
    pq_sk: str | None = None
    remote_pq_pk: str | None = None
    n_send: int = 0
    n_recv: int = 0
    need_send_ratchet: bool = False
    ratchet_counter: int = 0
    pq_interval: int = 0
    pq_epoch: int = 0
    skipped_message_keys: dict = field(default_factory=dict)