from src.triple_ratchet.crypto.kdf import derive_message_key, advance_chain_key

MAX_SKIP = 250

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

def skipped_message_keys(state, ratchet_pub, until_msg_num):
    expected_msg_num = state.n_recv + 1

    if until_msg_num < state.n_recv:
        return

    if until_msg_num - state.n_recv > MAX_SKIP:
        raise ValueError("Too many skipped messages")

    while expected_msg_num < until_msg_num:
        skipped_key = next_receiving_key(state)
        skipped_msg_num = state.n_recv
        state.skipped_message_keys[(ratchet_pub, skipped_msg_num)] = skipped_key
        expected_msg_num = state.n_recv + 1
