from src.triple_ratchet.ratchet.ratchet_state import RatchetState
from src.triple_ratchet.crypto.kdf import derive_directional_chains
from src.triple_ratchet.crypto.dh import generate_dh_keypair
from src.triple_ratchet.crypto.pq_kem import generate_pq_keypair

class RatchetStore:
    def __init__(self):
        self.states = {}

    def initialise_session(self, session_id, root_key, username, peer, pq_interval = 1):
        local_sk, local_pk = generate_dh_keypair()
        pq_pk, pq_sk = generate_pq_keypair()
        user_a, user_b,chain_a_to_b, chain_b_to_a = derive_directional_chains(root_key, username, peer)

        if username == user_a:
            ck_send = chain_a_to_b
            ck_recv = chain_b_to_a
        else:
            ck_send = chain_b_to_a
            ck_recv = chain_a_to_b

        self.states[session_id] = RatchetState(
            RK=root_key,
            CK_send=ck_send,
            CK_recv=ck_recv,
            sk_r=local_sk,
            pk_r=local_pk,
            remote_pk_r=None,
            pq_pk=pq_pk,
            pq_sk=pq_sk,
            remote_pq_pk=None,
            n_send = 0,
            n_recv = 0,
            need_send_ratchet=False,
            ratchet_counter=0,
            pq_interval=pq_interval,
            pq_epoch=0
        )

    def get_state(self, session_id):
        return self.states.get(session_id)

    def has_session(self, session_id):
        return session_id in self.states
