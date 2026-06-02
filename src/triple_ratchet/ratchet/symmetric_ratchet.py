from src.triple_ratchet.crypto.kdf import derive_message_key, advance_chain_key

def next_sending_key(state):
    message_key = derive_message_key(state.CK_send)
    state.CK_send = advance_chain_key(state.CK_send)
    state.n_send += 1
    return message_key


def next_receiving_key(state):
    message_key = derive_message_key(state.CK_recv)
    state.CK_recv = advance_chain_key(state.CK_recv)
    state.n_recv += 1
    return message_key