from src.triple_ratchet.crypto.dh import generate_dh_keypair, dh_shared_secret
from src.triple_ratchet.crypto.kdf import root_ratchet_step
from src.triple_ratchet.crypto.pq_kem import encapsulate, decapsulate
from src.triple_ratchet.utils.logging import log_asym_send, log_asym_recv

def should_pq_update(state):
    next_count = state.ratchet_counter + 1
    return state.pq_interval > 0 and next_count % state.pq_interval == 0

def receive_asym_ratchet_step(state, remote_dh_pk,remote_pq_pk, remote_counter, pq_ct=None):
    if state.ratchet_counter == 0:
        state.remote_pk_r = remote_dh_pk
        state.remote_pq_pk = remote_pq_pk
        state.need_send_ratchet = True

    if remote_counter == state.ratchet_counter:
        return

    dh_secret = dh_shared_secret(state.sk_r, remote_dh_pk)
    pq_secret = None
    if pq_ct is not None:
        pq_secret = decapsulate(pq_ct, state.pq_sk)
        state.pq_epoch += 1

    rk_before = state.RK
    ck_recv_before = state.CK_recv

    state.RK, state.CK_recv = root_ratchet_step(state.RK, dh_secret, pq_secret)
    log_asym_recv(remote_counter, state.pq_epoch,state.pk_r,remote_dh_pk,state.pq_pk,remote_pq_pk,dh_secret, pq_secret, rk_before, state.RK,ck_recv_before, state.CK_recv, pq_ct)
    state.remote_pk_r = remote_dh_pk
    state.remote_pq_pk = remote_pq_pk
    state.need_send_ratchet = True
    state.ratchet_counter += 1

def send_asym_ratchet_step(state):
    if not state.need_send_ratchet:
        return None
    if state.remote_pk_r is None:
        return None

    state.sk_r, state.pk_r = generate_dh_keypair()
    dh_secret = dh_shared_secret(state.sk_r, state.remote_pk_r)
    pq_ct = None
    pq_secret = None
    if should_pq_update(state):
        pq_ct, pq_secret = encapsulate(state.remote_pq_pk)
        state.pq_epoch += 1

    rk_before = state.RK
    ck_send_before = state.CK_recv

    state.RK, state.CK_send = root_ratchet_step(state.RK, dh_secret, pq_secret)

    log_asym_send(state.ratchet_counter,state.pq_epoch,state.pk_r, state.remote_pk_r,state.pq_pk,state.remote_pq_pk,dh_secret,pq_secret, rk_before, state.RK, ck_send_before,state.CK_send, pq_ct)

    state.need_send_ratchet = False
    state.ratchet_counter += 1
    return pq_ct