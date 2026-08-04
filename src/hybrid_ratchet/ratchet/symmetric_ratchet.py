from src.hybrid_ratchet.crypto.kdf import derive_message_key, advance_chain_key

MAX_SKIP = 250

def next_sending_key(state):
    '''
    Derives the next sending message key.

    A message key is derived from the current sending chain key before the
    sending chain is advanced and the sending message counter incremented.

    :param state: Current ratchet state.

    :return: The derived message key.
    '''
    message_key = derive_message_key(state.CK_send)
    state.CK_send = advance_chain_key(state.CK_send)
    state.n_send += 1
    return message_key

def next_receiving_key(state):
    '''
    Derives the next receiving message key.

    A message key is derived from the current receiving chain key before the
    receiving chain is advanced and the receiving message counter incremented.

    :param state: Current ratchet state.

    :return: The derived message key.
    '''
    message_key = derive_message_key(state.CK_recv)
    state.CK_recv = advance_chain_key(state.CK_recv)
    state.n_recv += 1
    return message_key

def skipped_message_keys(state, ratchet_pub, until_msg_num):
    '''
    Derives and stores skipped message keys for out-of-order message handling.

    Message keys are generated for all skipped messages up to, but not
    including, the received message. Each derived key is cached using the
    sender's ratchet public key and message number so that delayed messages
    can be decrypted if they arrive later.

    :param state: Current ratchet state.
    :param ratchet_pub: Senders current ratchet public key.
    :param until_msg_num: The message number of the received message.

    :return: ValueError: If the number of skipped messages exceeds MAX_SKIP.
    '''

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
