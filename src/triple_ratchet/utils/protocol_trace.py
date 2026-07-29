from datetime import datetime


LOG_SUMMARY = False

TRACE_ASYM_MESSAGES = False
TRACE_SYM_MESSAGES = False
TRACE_SKIPPED_MESSAGES = False
TRACE_SESSION_CONFIG = False


def timestamp():
    return datetime.now().strftime("%H:%M:%S")


def truncate(value, start=16, end=16):
    if value is None:
        return "None"

    value = str(value)

    if len(value) <= start + end:
        return value

    return f"{value[:start]}...{value[-end:]}"

def _print_trace(event, fields, should_print):
    '''Prints a consistently formatted protocol trace event.'''
    if not should_print:
        return

    print(f"\n[{timestamp()}] [{event}]")

    for name, value in fields.items():
        print(f"|{name}|={value}|")

    print()

def log_asym_send(
    counter,
    pq_epoch,
    local_dh_pk,
    remote_dh_pk,
    local_pq_pk,
    remote_pq_pk,
    dh_secret,
    pq_secret,
    rk_before,
    rk_after,
    ck_send_before,
    ck_send,
    pq_ct,
    is_ratchet_update,
):
    '''Logs sender-side asymmetric ratchet progression.'''

    fields = {
        "pq_epoch": pq_epoch,
        "ratchet_counter": counter,
        "pq_update": "yes" if is_ratchet_update else "no",
    }

    if not LOG_SUMMARY:
        fields.update(
            {
                "local_dh_pk": truncate(local_dh_pk),
                "remote_dh_pk": truncate(remote_dh_pk),
                "local_pq_pk": truncate(local_pq_pk),
                "remote_pq_pk": truncate(remote_pq_pk),
                "dh_secret": truncate(dh_secret),
                "pq_secret": truncate(pq_secret),
                "rk_before": truncate(rk_before),
                "rk_after": truncate(rk_after),
                "send_ck_before": truncate(ck_send_before),
                "send_ck_after": truncate(ck_send),
                "pq_ct": truncate(pq_ct),
            }
        )

    _print_trace("SEND_ASYM_RATCHET", fields, TRACE_ASYM_MESSAGES)


def log_asym_recv(
    counter,
    pq_epoch,
    local_dh_pk,
    remote_dh_pk,
    local_pq_pk,
    remote_pq_pk,
    dh_secret,
    pq_secret,
    rk_before,
    rk_after,
    ck_recv_before,
    ck_recv,
    pq_ct,
    is_ratchet_update,
):
    '''Logs receiver-side asymmetric ratchet progression.'''

    fields = {
        "pq_epoch": pq_epoch,
        "ratchet_counter": counter,
        "pq_update": "yes" if is_ratchet_update else "no",
    }

    if not LOG_SUMMARY:
        fields.update(
            {
                "local_dh_pk": truncate(local_dh_pk),
                "remote_dh_pk": truncate(remote_dh_pk),
                "local_pq_pk": truncate(local_pq_pk),
                "remote_pq_pk": truncate(remote_pq_pk),
                "dh_secret": truncate(dh_secret),
                "pq_secret": truncate(pq_secret),
                "rk_before": truncate(rk_before),
                "rk_after": truncate(rk_after),
                "recv_ck_before": truncate(ck_recv_before),
                "recv_ck_after": truncate(ck_recv),
                "pq_ct": truncate(pq_ct),
            }
        )

    _print_trace("RECV_ASYM_RATCHET", fields, TRACE_ASYM_MESSAGES)


def log_send_message(
    msg_num,
    message_key,
    ck_before,
    ck_after,
    nonce,
    ciphertext,
):
    '''Logs message-key and sending-chain progression.'''

    fields = {
        "msg_num": msg_num,
    }

    if not LOG_SUMMARY:
        fields.update(
            {
                "message_key": truncate(message_key),
                "send_ck_before": truncate(ck_before),
                "send_ck_after": truncate(ck_after),
                "nonce": truncate(nonce),
                "ciphertext": truncate(ciphertext),
            }
        )

    _print_trace("SEND_MESSAGE", fields, TRACE_SYM_MESSAGES)


def log_recv_message(
    msg_num,
    message_key,
    ck_before,
    ck_after,
    nonce,
    ciphertext,
    plaintext,
):
    '''Logs message decryption and receiving-chain progression.'''

    fields = {
        "msg_num": msg_num,
    }

    if not LOG_SUMMARY:
        fields.update(
            {
                "message_key": truncate(message_key),
                "recv_ck_before": truncate(ck_before),
                "recv_ck_after": truncate(ck_after),
                "nonce": truncate(nonce),
                "ciphertext": truncate(ciphertext),
                "plaintext": truncate(plaintext),
            }
        )

    _print_trace("RECV_MESSAGE", fields, TRACE_SYM_MESSAGES)


def log_skipped_message_gap(
    expected_msg_num,
    received_msg_num,
    skipped_count,
):
    '''Logs detection of an out-of-order message gap.'''

    _print_trace(
        "OUT_OF_ORDER_MESSAGE",
        {
            "expected_msg_num": expected_msg_num,
            "received_msg_num": received_msg_num,
            "keys_cached": skipped_count,
        },
        TRACE_SYM_MESSAGES,
    )


def log_skipped_key_used(msg_num, remaining_keys):
    '''Logs successful use of a previously cached skipped key.'''

    _print_trace(
        "SKIPPED_KEY_USED",
        {
            "msg_num": msg_num,
            "remaining_keys": remaining_keys,
        },
        TRACE_SYM_MESSAGES,
    )


def log_session_configuration(session_id, pq_interval):
    '''Logs the protocol configuration for a session.'''

    _print_trace(
        "SESSION_CONFIGURATION",
        {
            "session_id": session_id,
            "pq_interval": pq_interval,
        },
        TRACE_SESSION_CONFIG,
    )