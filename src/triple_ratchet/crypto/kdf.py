import hmac
import hashlib

def hkdf_expand(key, info):
    key = bytes.fromhex(key)
    return hmac.new(key, info, hashlib.sha256).digest().hex()

def derive_message_key(chain_key):
    return hkdf_expand(chain_key, b"message-key")

def advance_chain_key(chain_key):
    return hkdf_expand(chain_key, b"next-chain-key")

def root_ratchet_step(root_key, dh_secret, pq_secret=None):
    material = bytes.fromhex(dh_secret)
    if pq_secret is not None:
        material += bytes.fromhex(pq_secret)

    new_root_key = hkdf_expand(root_key, material+b"root-key")
    new_chain_key = hkdf_expand(root_key, material+b"chain-key")
    return new_root_key, new_chain_key