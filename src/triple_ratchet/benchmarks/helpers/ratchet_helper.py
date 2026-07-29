import json

from src.triple_ratchet.client.client_packets import build_message_packet
from src.triple_ratchet.client.ratchet_store import RatchetStore

from src.triple_ratchet.crypto.dh import generate_dh_keypair
from src.triple_ratchet.crypto.pq_kem import generate_pq_keypair
from src.triple_ratchet.ratchet.ratchet_engine import send_ratchet_step, receive_ratchet_step
from src.triple_ratchet.ratchet.ratchet_state import RatchetState


def create_test_states(root_key, pq_interval):
    '''
    Creates matching ratchet states for Alice and Bob.

    Both states are initialised with a shared root key, exchanged
    public keys, and the specified post-quantum update interval to
    support protocol testing.
    '''
    alice_ratchet_store = RatchetStore()
    bob_ratchet_store = RatchetStore()

    alice_dh_sk, alice_dh_pk = generate_dh_keypair()
    bob_dh_sk, bob_dh_pk = generate_dh_keypair()

    alice_pq_pk, alice_pq_sk = generate_pq_keypair()
    bob_pq_pk, bob_pq_sk = generate_pq_keypair()

    alice_state = RatchetState(
        RK=root_key,
        CK_send=None,
        CK_recv=None,
        sk_r=alice_dh_sk,
        pk_r=alice_dh_pk,
        remote_pk_r=bob_dh_pk,
        pq_pk=alice_pq_pk,
        pq_sk=alice_pq_sk,
        remote_pq_pk=bob_pq_pk,
        n_send = 0,
        n_recv = 0,
        need_send_ratchet=True,
        ratchet_counter=0,
        pq_interval=pq_interval,
        pq_epoch=0,
    )

    alice_ratchet_store.states["test-session"] = alice_state

    bob_state = RatchetState(
        RK=root_key,
        CK_send=None,
        CK_recv=None,
        sk_r=bob_dh_sk,
        pk_r=bob_dh_pk,
        remote_pk_r=alice_dh_pk,
        pq_pk=bob_pq_pk,
        pq_sk=bob_pq_sk,
        remote_pq_pk=alice_pq_pk,
        n_send=0,
        n_recv=0,
        need_send_ratchet=True,
        ratchet_counter=0,
        pq_interval=pq_interval,
        pq_epoch=0,
    )
    bob_ratchet_store.states["test-session"] = bob_state

    return alice_ratchet_store, bob_ratchet_store

def send_test_message(ratchet_store, session_id,sender, recipient, plaintext):
    '''Constructs an encrypted message packet for use in protocol benchmarks.'''
    header, ciphertext = send_ratchet_step(ratchet_store, session_id, plaintext )

    return build_message_packet(
        sender,
        recipient,
        header,
        ciphertext
    )

def receive_test_message(ratchet_store, packet):
    '''Processes a test message packet and returns the decrypted plaintext.'''
    return receive_ratchet_step(ratchet_store, packet.payload["header"], packet.payload["message"]["ciphertext"], packet.payload["message"]["nonce"])