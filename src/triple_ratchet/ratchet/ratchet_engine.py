from src.triple_ratchet.crypto.aead import encrypt, decrypt
from src.triple_ratchet.client.client_packets import build_message_header
from src.triple_ratchet.ratchet.asymmetric_ratchet import send_asym_ratchet_step, receive_asym_ratchet_step
from src.triple_ratchet.ratchet.symmetric_ratchet import next_sending_key, next_receiving_key, skipped_message_keys

def send_ratchet_step(ratchet_store, session_id, plaintext):
    state = ratchet_store.get_state(session_id)
    pq_ct, is_ratchet_update = send_asym_ratchet_step(state)
    header = build_message_header(state,session_id, pq_ct)
    header["is_ratchet_update"] = is_ratchet_update
    message_key = next_sending_key(state)
    cipher_text= encrypt(message_key, plaintext, header)
    return header, cipher_text

def receive_ratchet_step(ratchet_store, header, cipher_text, nonce):
    session_id = header["session_id"]
    state = ratchet_store.get_state(session_id)

    ratchet_pub = header["ratchet_pub"]
    ratchet_counter = header["ratchet_counter"]
    msg_num = header["msg_num"]

    key_id = (ratchet_pub, msg_num)

    if key_id in state.skipped_message_keys:
        message_key = state.skipped_message_keys[key_id]
        plaintext = decrypt(message_key, nonce, cipher_text, header)
        del state.skipped_message_keys[key_id]
        return plaintext

    if ratchet_counter < state.ratchet_counter:
        raise ValueError("Old message key not found")

    if ratchet_counter == state.ratchet_counter and ratchet_pub != state.remote_pk_r:
        raise ValueError("Ratchet public key doesn't match current ratchet chain")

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

    if msg_num > expected_msg_num:
        skipped_message_keys(state, ratchet_pub, msg_num)

    message_key = next_receiving_key(state)

    plaintext = decrypt(message_key, nonce, cipher_text, header)
    return plaintext