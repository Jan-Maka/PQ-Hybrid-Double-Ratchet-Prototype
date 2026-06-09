from src.triple_ratchet.crypto.aead import encrypt, decrypt
from src.triple_ratchet.protocol.client_packets import build_message_header
from src.triple_ratchet.ratchet.asymmetric_ratchet import send_asym_ratchet_step, receive_asym_ratchet_step
from src.triple_ratchet.ratchet.symmetric_ratchet import next_sending_key, next_receiving_key, skipped_message_keys
from src.triple_ratchet.utils.logging import log_send_message, log_recv_message

def send_ratchet_step(ratchet_store, session_id, plaintext):
    state = ratchet_store.get_state(session_id)
    pq_ct = send_asym_ratchet_step(state)
    header = build_message_header(state,session_id, pq_ct)
    msg_num = state.n_send
    ck_before = state.CK_send
    message_key = next_sending_key(state)
    ck_after = state.CK_send
    cipher_text= encrypt(message_key, plaintext, header)
    log_send_message(msg_num, message_key,ck_before,ck_after, cipher_text["nonce"], cipher_text["ciphertext"])
    return header, cipher_text

def receive_ratchet_step(ratchet_store, header, cipher_text, nonce):
    session_id = header["session_id"]
    state = ratchet_store.get_state(session_id)
    receive_asym_ratchet_step(state,header["ratchet_pub"],header["pq_pub"], header["ratchet_counter"],header["pq_ct"])
    msg_num = header["msg_num"]
    ck_before = state.CK_recv

    # Handling skipped messages
    key_id = (header["ratchet_pub"], msg_num)
    expected_msg_num = state.n_recv+1
    if key_id in state.skipped_message_keys:
        message_key = state.skipped_message_keys.pop(key_id)
    elif msg_num < expected_msg_num:
        raise ValueError("Old message key not found")
    elif msg_num == expected_msg_num:
        message_key = next_receiving_key(state)
    else:
        skipped_message_keys(state,header["ratchet_pub"], msg_num)
        message_key = next_receiving_key(state)


    ck_after = state.CK_recv
    plaintext = decrypt(message_key, nonce, cipher_text, header)
    log_recv_message(msg_num, message_key,ck_before,ck_after,nonce, cipher_text,plaintext)
    return plaintext