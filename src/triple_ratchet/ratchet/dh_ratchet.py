from src.triple_ratchet.crypto.dh import generate_dh_keypair, dh_shared_secret
from src.triple_ratchet.crypto.kdf import root_ratchet_step

def receive_dh_ratchet_step(state, remote_public_key):
    if remote_public_key == state.remote_pk_r:
        return

    state.remote_pk_r = remote_public_key

    dh_secret = dh_shared_secret(state.sk_r, remote_public_key)
    state.RK = root_ratchet_step(state.RK, dh_secret)

    state.n_recv = 0
    state.need_send_ratchet = True
    state.ratchet_counter += 1

def send_dh_ratchet_step(state):
    if not state.need_send_ratchet:
        return

    state.sk_r, state.pk_r = generate_dh_keypair()
    dh_secret = dh_shared_secret(state.sk_r, state.remote_pk_r)

    state.RK = root_ratchet_step(state.RK, dh_secret)
    state.n_send = 0
    state.need_send_ratchet = False

    state.ratchet_counter += 1