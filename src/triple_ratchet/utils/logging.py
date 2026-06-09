from datetime import datetime


LOG_SECRETS = True

def timestamp():
    return datetime.now().strftime("%H:%M:%S")

def log_asym_send(counter,pq_epoch,local_dh_pk,remote_dh_pk,local_pq_pk,remote_pq_pk, dh_secret, pq_secret, rk_before, rk_after, ck_send_before ,ck_send, pq_ct):
    print("-"*150)
    print(f"[{timestamp()}] [SEND_ASYM_RATCHET]")
    print(f"|pq_epoch|={pq_epoch}|")
    print(f"|ratchet_counter|={counter}")
    print(f"|local_dh_pk|={local_dh_pk}|")
    print(f"|remote_dh_pk|={remote_dh_pk}|")
    print(f"|local_pq_pk|={local_pq_pk}|")
    print(f"|remote_pq_pk|={remote_pq_pk}|")
    print(f"|dh_secret|={dh_secret}|")
    print(f"|pq_secret|={pq_secret}|")
    print(f"|rk_before|={rk_before}|")
    print(f"|rk_after|={rk_after}|")
    print(f"|ck_send_before|={ck_send_before}|")
    print(f"|ck_send|={ck_send}|")
    print(f"|pq_ct|={pq_ct}|")
    print("-"*150)

def log_asym_recv(counter, pq_epoch,local_dh_pk,remote_dh_pk,local_pq_pk,remote_pq_pk,dh_secret, pq_secret, rk_before, rk_after, ck_recv_before,ck_recv, pq_ct):
    print("-"*150)
    print(f"\n[{timestamp()}] [RECV_ASYM_RATCHET]")
    print(f"|ratchet_counter|={counter}")
    print(f"|pq_epoch|={pq_epoch}|")
    print(f"|local_dh_pk|={local_dh_pk}|")
    print(f"|remote_dh_pk|={remote_dh_pk}|")
    print(f"|local_pq_pk|={local_pq_pk}|")
    print(f"|remote_pq_pk|={remote_pq_pk}|")
    print(f"|dh_secret|={dh_secret}|")
    print(f"|pq_secret|={pq_secret}|")
    print(f"|rk_before|={rk_before}|")
    print(f"|rk_after|={rk_after}|")
    print(f"|ck_recv_before|={ck_recv_before}|")
    print(f"|ck_recv_after|={ck_recv}|")
    print(f"|pq_ct|={pq_ct}|")
    print("-"*150)

def log_send_message(msg_num, message_key, ck_before, ck_after, nonce, ciphertext):
    print("-"*150)
    print(f"\n[{timestamp()}] [SEND_MESSAGE]")
    print(f"|msg_num|={msg_num}|")
    print(f"|message_key|={message_key}|")
    print(f"|ck_send_before|={ck_before}|")
    print(f"|ck_send_after|={ck_after}|")
    print(f"|nonce|={nonce}|")
    print(f"|ciphertext|={ciphertext}|")
    print("-"*150)

def log_recv_message(msg_num, message_key, ck_before, ck_after, nonce, ciphertext, plaintext):
    print("-"*150)
    print(f"\n[{timestamp()}] [RECV_MESSAGE]")
    print(f"|msg_num|={msg_num}|")
    print(f"|message_key|={message_key}|")
    print(f"|ck_recv_before|={ck_before}|")
    print(f"|ck_recv_after|={ck_after}|")
    print(f"|nonce|={nonce}|")
    print(f"|ciphertext|={ciphertext}|")
    print(f"|plaintext|={plaintext}|")
    print("-"*150)

def log_metric(name, value):
    print(f"\n[{timestamp()}] [METRIC] {name}={value}")