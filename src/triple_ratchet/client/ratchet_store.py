from src.triple_ratchet.ratchet.ratchet_state import RatchetState

class RatchetStore:
    def __init__(self):
        self.states = {}

    def initialise_session(self, session_id, root_key, local_prekeys,peer_prekeys,pq_interval = 1):
        local_pk, local_sk, pq_pk, pq_sk = local_prekeys["dh_pk"], local_prekeys["dh_sk"], local_prekeys["pq_pk"], local_prekeys["pq_sk"]
        remote_pk_r, remote_pq_pk = peer_prekeys["dh_prekey"], peer_prekeys["pq_prekey"]

        self.states[session_id] = RatchetState(
            RK=root_key,
            CK_send=None,
            CK_recv=None,
            sk_r=local_sk,
            pk_r=local_pk,
            remote_pk_r=remote_pk_r,
            pq_pk=pq_pk,
            pq_sk=pq_sk,
            remote_pq_pk=remote_pq_pk,
            n_send = 0,
            n_recv = 0,
            need_send_ratchet=True,
            ratchet_counter=0,
            pq_interval=pq_interval,
            pq_epoch=0
        )

    def get_state(self, session_id):
        return self.states.get(session_id)

    def has_session(self, session_id):
        return session_id in self.states
