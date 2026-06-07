from src.triple_ratchet.crypto.aead import encrypt, decrypt
from src.triple_ratchet.protocol.client_packets import build_message_header
from src.triple_ratchet.ratchet.asymmetric_ratchet import send_asym_ratchet_step, receive_asym_ratchet_step
from src.triple_ratchet.ratchet.symmetric_ratchet import next_sending_key, next_receiving_key


def send_ratchet_step(ratchet_store, session_id, plaintext):
    state = ratchet_store.get_state(session_id)
    pq_ct = send_asym_ratchet_step(state)
    header = build_message_header(state,session_id, pq_ct)
    message_key = next_sending_key(state)
    cipher_text= encrypt(message_key, plaintext, header)
    print(header)
    return header, cipher_text

def receive_ratchet_step(ratchet_store, header, cipher_text, nonce):
    session_id = header["session_id"]
    state = ratchet_store.get_state(session_id)
    receive_asym_ratchet_step(state,header["ratchet_pub"],header["pq_pub"], header["ratchet_counter"],header["pq_ct"])
    message_key = next_receiving_key(state)
    plaintext = decrypt(message_key, nonce, cipher_text, header)
    return plaintext