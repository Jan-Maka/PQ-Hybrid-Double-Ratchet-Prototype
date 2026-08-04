from src.hybrid_ratchet.crypto.aead import encrypt, decrypt
from src.hybrid_ratchet.client.client_packets import build_message_header
from src.hybrid_ratchet.ratchet.asymmetric_ratchet import send_asym_ratchet_step, receive_asym_ratchet_step
from src.hybrid_ratchet.ratchet.symmetric_ratchet import next_sending_key, next_receiving_key, skipped_message_keys
from src.hybrid_ratchet.utils.protocol_trace import log_send_message, log_recv_message, log_skipped_message_gap, \
    log_skipped_key_used


def send_ratchet_step(ratchet_store, session_id, plaintext):
    '''
    Performs a complete sending ratchet step.

    Retrieves the current ratchet state, performs an asymmetric ratchet
    update if required, derives the next message key, encrypts the
    plaintext, and constructs the message header for transmission.

    :param ratchet_store: Storage containing the active ratchet states.
    :param session_id: Identifier of the communication session.
    :param plaintext: The message to be encrypted.
    :return: A tuple containing the message header and encrypted payload
    ready for transmission.
    '''

    state = ratchet_store.get_state(session_id)
    pq_ct, is_ratchet_update = send_asym_ratchet_step(state)
    header = build_message_header(state,session_id, pq_ct, is_ratchet_update)

    # Used for logging purposes
    ck_before = state.CK_send

    message_key = next_sending_key(state)
    cipher_text= encrypt(message_key, plaintext, header)

    log_send_message(
        header["msg_num"],
        message_key,
        ck_before,
        state.CK_send,
        cipher_text["nonce"],
        cipher_text["ciphertext"],
    )

    return header, cipher_text

def receive_ratchet_step(ratchet_store, header, cipher_text, nonce):
    '''
    Performs a complete receiving ratchet step.

    Retrieves the current ratchet state, processes any required asymmetric
    ratchet update, handles out-of-order messages using stored message keys,
    derives the appropriate receiving message key, and decrypts the
    received ciphertext.

    :param ratchet_store: Storage containing the active ratchet states.
    :param header: Protocol header accompanying the received message.
    :param cipher_text: The encrypted message payload.
    :param nonce: The AES-GCM nonce used during encryption.
    :return: Plaintext of the decrypted received message.
    '''

    session_id = header["session_id"]
    state = ratchet_store.get_state(session_id)

    ratchet_pub = header["ratchet_pub"]
    ratchet_counter = header["ratchet_counter"]
    msg_num = header["msg_num"]

    key_id = (ratchet_pub, msg_num)

    # Reuse a previously stored message key for an out-of-order message.
    if key_id in state.skipped_message_keys:
        log_skipped_key_used(msg_num, len(state.skipped_message_keys))

        message_key = state.skipped_message_keys[key_id]
        plaintext = decrypt(message_key, nonce, cipher_text, header)
        del state.skipped_message_keys[key_id]

        log_recv_message(
            msg_num,
            message_key,
            state.CK_recv,
            state.CK_recv,
            nonce,
            cipher_text,
            plaintext,
        )

        return plaintext

    if ratchet_counter < state.ratchet_counter:
        raise ValueError("Old message key not found")

    if ratchet_counter == state.ratchet_counter and ratchet_pub != state.remote_pk_r:
        raise ValueError("Ratchet public key doesn't match current ratchet chain")

    # Perform an asymmetric ratchet when the sender has advanced to a new ratchet chain.
    if ratchet_counter > state.ratchet_counter:
        receive_asym_ratchet_step(
            state,
            ratchet_pub,
            header["pq_pub"],
            ratchet_counter,
            header.get("pq_ct"),
        )

    expected_msg_num = state.n_recv + 1

    if msg_num < expected_msg_num:
        raise ValueError("Old message key not found")

    # Used for logging purposes
    ck_before = state.CK_recv

    # Derive and cache skipped message keys until the received message is reached.
    if msg_num > expected_msg_num:
        skipped_message_keys(state, ratchet_pub, msg_num)

        log_skipped_message_gap(expected_msg_num, msg_num, msg_num-expected_msg_num)

    message_key = next_receiving_key(state)

    plaintext = decrypt(message_key, nonce, cipher_text, header)

    log_recv_message(
        msg_num,
        message_key,
        ck_before,
        state.CK_recv,
        nonce,
        cipher_text,
        plaintext,
    )

    return plaintext