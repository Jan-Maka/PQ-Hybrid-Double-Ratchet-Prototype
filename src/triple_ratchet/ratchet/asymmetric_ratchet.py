from src.triple_ratchet.crypto.dh import generate_dh_keypair, dh_shared_secret
from src.triple_ratchet.crypto.kdf import root_ratchet_step
from src.triple_ratchet.crypto.pq_kem import encapsulate, decapsulate, generate_pq_keypair
from src.triple_ratchet.utils.protocol_trace import log_asym_send, log_asym_recv

def should_pq_update(state):
    '''
    Determines whether the next ratchet step should perform a
    post-quantum key update.

    A post-quantum update is triggered whenever the next ratchet step
    reaches the configured post-quantum update interval. An interval of
    zero disables periodic post-quantum updates.

    :param state: Current ratchet state containing the ratchet counter and
    configured post-quantum update interval.
    :return: True if the next ratchet step should include a post-quantum
    key update; otherwise False.
    '''
    next_count = state.ratchet_counter + 1
    return state.pq_interval > 0 and next_count % state.pq_interval == 0

def receive_asym_ratchet_step(state, remote_dh_pk,remote_pq_pk, remote_counter, pq_ct=None):
    '''
    Performs the receiving asymmetric ratchet step.

    This function is executed when a message containing a new remote
    Diffie-Hellman public key is received. It advances the receiving
    ratchet by computing a fresh Diffie-Hellman shared secret and updating
    the root and receiving chain keys. When a post-quantum shared secret
    is recovered and incorporated into the root ratchet to provide hybrid
    key evolution.

    Following the root ratchet update, the sender's public keys become the
    new remote ratchet keys and a fresh local Diffie-Hellman key pair is
    generated in preparation for the next sending ratchet.

    :param state: Current ratchet state.
    :param remote_dh_pk: The senders new X25519 public key.
    :param remote_pq_pk: The senders current ML-KEM public key.
    :param remote_counter: The senders ratchet counter associated with
    the received asymmetric ratchet step.
    :param pq_ct: The encapsulated ML-KEM ciphertext used to recover the
    post-quantum shared secret. If omitted only classical Diffie-Hellman
    secret is incorporated into the root ratchet.
    :return:
    '''
    if remote_counter <= state.ratchet_counter:
        return

    # Compute the new Diffie-Hellman shared secret.
    dh_secret = dh_shared_secret(state.sk_r, remote_dh_pk)

    # Recover the post-quantum shared secret if a PQ ciphertext was received.
    pq_secret = None
    if pq_ct is not None:
        pq_secret = decapsulate(pq_ct, state.pq_sk)
        state.pq_epoch += 1

    # Used for logging purposes
    rk_before = state.RK
    ck_recv_before = state.CK_recv

    # Advance the root ratchet and derive a fresh receiving chain key.
    state.RK, state.CK_recv = root_ratchet_step(state.RK, dh_secret, pq_secret)

    log_asym_recv(
        remote_counter,
        state.pq_epoch,
        state.pk_r,
        remote_dh_pk,
        state.pq_pk,
        remote_pq_pk,
        dh_secret,
        pq_secret,
        rk_before,
        state.RK,
        ck_recv_before,
        state.CK_recv,
        pq_ct,
        pq_ct is not None
    )

    # Store the senders latest Diffie-Hellman and post-quantum public keys.
    state.remote_pk_r = remote_dh_pk
    state.remote_pq_pk = remote_pq_pk

    # Indicate that the next outbound message must perform a sending ratchet.
    state.need_send_ratchet = True

    # Synchronise the local ratchet counter with the senders ratchet state.
    state.ratchet_counter = remote_counter

    # Reset the receive message counter for the newly established receiving chain.
    state.n_recv = 0

def send_asym_ratchet_step(state):
    '''
    Performs the sending asymmetric ratchet step.

    A fresh X25519 key pair is generated to derive a new Diffie-Hellman shared
    secret with the recipient. When a post-quantum update is required, an
    ML-KEM shared secret is also incorporated into the root ratchet. The root
    key and sending chain key are then updated before the local ratchet state
    is prepared for subsequent messages.

    :param state: Current ratchet state.
    :return: A tuple containing optional M;L-KEM ciphertext generated and a
    boolean indicating whether a send ratchet was performed.
    '''

    # No sending ratchet is required until a new remote public key is received.
    if not state.need_send_ratchet:
        return None, False

    # Generate a fresh local Diffie-Hellman key pair.
    state.sk_r, state.pk_r = generate_dh_keypair()

    #Derive the new Diffie-Hellman shared secret.
    dh_secret = dh_shared_secret(state.sk_r, state.remote_pk_r)

    pq_ct = None
    pq_secret = None

    # Perform a periodic post-quantum ratchet update when required.
    if should_pq_update(state):
        #Encapsulate a fresh post-quantum shared secret for the recipient.
        pq_ct, pq_secret = encapsulate(state.remote_pq_pk)
        # Advance the post-quantum epoch and generate the next local ML-kem key pair.
        state.pq_epoch += 1
        state.pq_pk, state.pq_sk = generate_pq_keypair()

    # Used for logging purposes
    rk_before = state.RK
    ck_send_before = state.CK_send

    # Advance the root ratchet and derive a fresh sending chain key.
    state.RK, state.CK_send = root_ratchet_step(state.RK, dh_secret, pq_secret)

    log_asym_send(
        state.ratchet_counter,
        state.pq_epoch,
        state.pk_r,
        state.remote_pk_r,
        state.pq_pk,
        state.remote_pq_pk,
        dh_secret,pq_secret,
        rk_before,
        state.RK,
        ck_send_before,
        state.CK_send,
        pq_ct,
        pq_ct is not None
    )

    # The sending ratchet has completed successfully.
    state.need_send_ratchet = False

    # Advance the asymmetric ratchet counter.
    state.ratchet_counter += 1

    # Reset the sending message counter for the new sending chain.
    state.n_send = 0

    return pq_ct, True