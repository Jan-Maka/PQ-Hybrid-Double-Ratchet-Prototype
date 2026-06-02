import hmac
import hashlib

def hkdf_expand(key, info):
    key = bytes.fromhex(key)
    return hmac.new(key, info, hashlib.sha256).digest().hex()

def derive_directional_chains(root_key, user1, user2):
    user_a, user_b = sorted([user1, user2])
    chain_a_to_b = hkdf_expand(root_key, f"{user_a}->{user_b}".encode())
    chain_b_to_a = hkdf_expand(root_key, f"{user_b}->{user_a}".encode())
    return user_a, user_b, chain_a_to_b, chain_b_to_a

def derive_message_key(chain_key):
    return hkdf_expand(chain_key, b"message-key")

def advance_chain_key(chain_key):
    return hkdf_expand(chain_key, b"next_chain_key")

def root_ratchet_step(root_key, dh_secret):
    return hkdf_expand(root_key, bytes.fromhex(dh_secret)+b"dh_secret")